//! One ONNX model, checked by its SHA-256 before it is parsed, run by tract (pure Rust: no native library, no network).
//! A model is prepared once per input size and kept; once prepared it is only read, so several threads run it at once.
use sha2::{Digest, Sha256};
use sog_ocr::spread::spread;
use std::collections::HashMap;
use tract_onnx::pb::tensor_shape_proto::dimension::Value as Dim;
use tract_onnx::pb::type_proto::Value as Kind;
use tract_onnx::pb::ValueInfoProto;
use tract_onnx::prelude::*;

pub enum Failure {
    /// the file is absent, unreadable, or is not the one of the expected SHA-256
    Model(String),
    /// tract cannot prepare or run this model (an operator it does not have, a shape it cannot settle)
    Engine(String),
}

type Plan = TypedRunnableModel<TypedModel>;

pub struct Model {
    proto: tract_onnx::pb::ModelProto,
    plans: HashMap<(usize, usize), Plan>,
    pub meta: HashMap<String, String>,
    pub sha256: String,
}

fn plan(proto: &tract_onnx::pb::ModelProto, h: usize, w: usize) -> Result<Plan, Failure> {
    tract_onnx::onnx()
        .model_for_proto_model(proto)
        .and_then(|m| m.with_input_fact(0, f32::fact([1, 3, h, w]).into()))
        .and_then(|m| m.into_optimized())
        .and_then(|m| m.into_runnable())
        .map_err(|e| Failure::Engine(format!("{:#}", e)))
}

fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{:02x}", b)).collect()
}

/// These models name their free dimensions `DynamicDimension.0`: tract reads the name of a dimension as an expression and
/// stops at the dot. An input keeps its free dimensions under a name tract can read (its size is given at each run); an
/// output or an inner value loses the shape it declares, which tract works out by itself from the input.
fn settle(info: &mut ValueInfoProto, input: bool) {
    if let Some(Kind::TensorType(tensor)) = info.r#type.as_mut().and_then(|t| t.value.as_mut()) {
        if !input {
            tensor.shape = None;
        } else if let Some(shape) = tensor.shape.as_mut() {
            for (i, dim) in shape.dim.iter_mut().enumerate() {
                if matches!(dim.value, Some(Dim::DimParam(_))) {
                    dim.value = Some(Dim::DimParam(format!("d{}", i)));
                }
            }
        }
    }
}

impl Model {
    /// `expected`: the SHA-256 the file must have, in hexadecimal. There is nowhere else to take a model from.
    pub fn load(path: &str, expected: &str) -> Result<Model, Failure> {
        let data = std::fs::read(path).map_err(|e| Failure::Model(format!("{}: {}", path, e.kind())))?;
        let sha256 = hex(&Sha256::digest(&data));
        if !sha256.eq_ignore_ascii_case(expected) {
            return Err(Failure::Model(format!("{}: SHA-256 {}, not the expected one", path, sha256)));
        }
        let mut proto = tract_onnx::onnx()
            .proto_model_for_read(&mut std::io::Cursor::new(&data))
            .map_err(|e| Failure::Engine(format!("{}: {:#}", path, e)))?;
        if let Some(graph) = proto.graph.as_mut() {
            graph.input.iter_mut().for_each(|v| settle(v, true));
            graph.output.iter_mut().for_each(|v| settle(v, false));
            graph.value_info.iter_mut().for_each(|v| settle(v, false));
        }
        let meta = proto.metadata_props.iter().map(|p| (p.key.clone(), p.value.clone())).collect();
        Ok(Model { proto, plans: HashMap::new(), meta, sha256 })
    }

    /// Prepares the model for each of these input sizes (height, width) it is not yet prepared for, several at once.
    pub fn prepare(&mut self, sizes: &[(usize, usize)], threads: usize) -> Result<(), Failure> {
        let mut todo: Vec<(usize, usize)> = Vec::new();
        for size in sizes {
            if !self.plans.contains_key(size) && !todo.contains(size) {
                todo.push(*size);
            }
        }
        let proto = &self.proto;
        let built = spread(&todo, threads, |_, size| plan(proto, size.0, size.1));
        for (size, one) in todo.iter().zip(built) {
            self.plans.insert(*size, one?);
        }
        Ok(())
    }

    /// Runs the model on one image of `h` x `w` (planar floats, 3 channels), a size it was prepared for. Returns the shape
    /// and the values of its first output.
    pub fn run(&self, h: usize, w: usize, input: Vec<f32>) -> Result<(Vec<usize>, Vec<f32>), Failure> {
        let plan = self.plans.get(&(h, w)).ok_or_else(|| Failure::Engine(format!("not prepared for {} x {}", w, h)))?;
        let tensor: Tensor = tract_ndarray::Array4::from_shape_vec((1, 3, h, w), input)
            .map_err(|e| Failure::Engine(e.to_string()))?
            .into();
        let out = plan.run(tvec!(tensor.into())).map_err(|e| Failure::Engine(format!("{:#}", e)))?;
        let view = out[0].to_array_view::<f32>().map_err(|e| Failure::Engine(format!("{:#}", e)))?;
        Ok((view.shape().to_vec(), view.iter().copied().collect()))
    }
}
