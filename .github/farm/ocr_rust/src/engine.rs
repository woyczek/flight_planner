//! One ONNX model, checked by its SHA-256 before it is parsed, run by tract (pure Rust: no native library, no network).
//! A model is prepared once per input size and kept.
use sha2::{Digest, Sha256};
use std::collections::HashMap;
use tract_onnx::prelude::*;

pub enum Failure {
    /// the file is absent, unreadable, or is not the one of the expected SHA-256
    Model(String),
    /// tract cannot prepare or run this model (an operator it does not have, a shape it cannot settle)
    Engine(String),
}

pub struct Model {
    proto: tract_onnx::pb::ModelProto,
    plans: HashMap<(usize, usize), TypedRunnableModel<TypedModel>>,
    pub meta: HashMap<String, String>,
    pub sha256: String,
    pub bytes: usize,
}

fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{:02x}", b)).collect()
}

impl Model {
    /// `expected`: the SHA-256 the file must have, in hexadecimal. There is nowhere else to take a model from.
    pub fn load(path: &str, expected: &str) -> Result<Model, Failure> {
        let data = std::fs::read(path).map_err(|e| Failure::Model(format!("{}: {}", path, e.kind())))?;
        let sha256 = hex(&Sha256::digest(&data));
        if !sha256.eq_ignore_ascii_case(expected) {
            return Err(Failure::Model(format!("{}: SHA-256 {}, not the expected one", path, sha256)));
        }
        let proto = tract_onnx::onnx()
            .proto_model_for_read(&mut std::io::Cursor::new(&data))
            .map_err(|e| Failure::Engine(format!("{}: {:#}", path, e)))?;
        let meta = proto.metadata_props.iter().map(|p| (p.key.clone(), p.value.clone())).collect();
        Ok(Model { proto, plans: HashMap::new(), meta, sha256, bytes: data.len() })
    }

    /// Runs the model on one image of `h` x `w` (planar floats, 3 channels). Returns the shape and the values of its first output.
    pub fn run(&mut self, h: usize, w: usize, input: Vec<f32>) -> Result<(Vec<usize>, Vec<f32>), Failure> {
        if !self.plans.contains_key(&(h, w)) {
            let plan = tract_onnx::onnx()
                .model_for_proto_model(&self.proto)
                .and_then(|m| m.with_input_fact(0, f32::fact([1, 3, h, w]).into()))
                .and_then(|m| m.into_optimized())
                .and_then(|m| m.into_runnable())
                .map_err(|e| Failure::Engine(format!("{:#}", e)))?;
            self.plans.insert((h, w), plan);
        }
        let tensor: Tensor = tract_ndarray::Array4::from_shape_vec((1, 3, h, w), input)
            .map_err(|e| Failure::Engine(e.to_string()))?
            .into();
        let out = self.plans[&(h, w)].run(tvec!(tensor.into())).map_err(|e| Failure::Engine(format!("{:#}", e)))?;
        let view = out[0].to_array_view::<f32>().map_err(|e| Failure::Engine(format!("{:#}", e)))?;
        Ok((view.shape().to_vec(), view.iter().copied().collect()))
    }
}
