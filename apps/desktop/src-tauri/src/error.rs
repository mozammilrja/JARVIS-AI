//! Typed shell errors, serialized to the frontend as `{ code, message }`.

use serde::ser::SerializeStruct;
use serde::{Serialize, Serializer};

#[derive(Debug, Clone, thiserror::Error, PartialEq, Eq)]
pub enum ShellError {
    #[error("refusing to run as root")]
    RunningAsRoot,
    #[error("backend executable not found: {0}")]
    BackendNotFound(String),
    #[error("failed to start backend: {0}")]
    SpawnFailed(String),
    #[error("backend did not report its port in time")]
    HandshakeTimeout,
    #[error("backend handshake was invalid: {0}")]
    HandshakeInvalid(String),
    #[error("backend did not become ready in time")]
    ReadyTimeout,
    #[error("backend exited: {0}")]
    BackendExited(String),
    #[error("secure random source unavailable: {0}")]
    Entropy(String),
}

impl ShellError {
    pub fn code(&self) -> &'static str {
        match self {
            Self::RunningAsRoot => "ERR_SHELL_ROOT",
            Self::BackendNotFound(_) => "ERR_SHELL_BACKEND_NOT_FOUND",
            Self::SpawnFailed(_) => "ERR_SHELL_SPAWN_FAILED",
            Self::HandshakeTimeout => "ERR_SHELL_HANDSHAKE_TIMEOUT",
            Self::HandshakeInvalid(_) => "ERR_SHELL_HANDSHAKE_INVALID",
            Self::ReadyTimeout => "ERR_SHELL_READY_TIMEOUT",
            Self::BackendExited(_) => "ERR_SHELL_BACKEND_EXITED",
            Self::Entropy(_) => "ERR_SHELL_ENTROPY",
        }
    }
}

impl Serialize for ShellError {
    fn serialize<S: Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        let mut s = serializer.serialize_struct("ShellError", 2)?;
        s.serialize_field("code", self.code())?;
        s.serialize_field("message", &self.to_string())?;
        s.end()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn serializes_code_and_message() {
        let v = serde_json::to_value(ShellError::ReadyTimeout).unwrap_or_default();
        assert_eq!(v["code"], "ERR_SHELL_READY_TIMEOUT");
        assert_eq!(v["message"], "backend did not become ready in time");
    }
}
