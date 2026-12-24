//! The parts of the reader that need no inference engine: the image, the boxes of the detector, the decoding of the
//! recogniser. Standard library only, so they compile and test alone.
#![forbid(unsafe_code)]
pub mod ctc;
pub mod detect;
pub mod image;
pub mod spread;
