//! Read-only activity over a dedicated, explicitly paired local channel.
#[cfg(all(target_os = "linux", feature = "frontend"))]
pub(crate) mod handoff;
#[cfg(target_os = "linux")]
pub mod pairing;
#[cfg(target_os = "linux")]
pub mod service;
#[cfg(target_os = "linux")]
mod source;
#[cfg(target_os = "linux")]
pub use source::ActivitySource;
use std::io::{self, Read, Write};

const HELLO: &[u8] = b"loushang.mux-observation/v1";
const MAX_PAYLOAD: usize = 544;
const HEADER: usize = 17;

fn invalid() -> io::Error {
    io::ErrorKind::InvalidData.into()
}

fn receive(input: &mut impl Read) -> io::Result<Vec<u8>> {
    receive_at_least(input, HEADER)
}

fn receive_at_least(input: &mut impl Read, minimum: usize) -> io::Result<Vec<u8>> {
    let mut size = [0; 4];
    input.read_exact(&mut size)?;
    let size = u32::from_be_bytes(size) as usize;
    if !(minimum..=MAX_PAYLOAD).contains(&size) {
        return Err(invalid());
    }
    let mut payload = vec![0; size];
    input.read_exact(&mut payload)?;
    Ok(payload)
}

fn send(output: &mut impl Write, frame: &[u8]) -> io::Result<()> {
    output.write_all(&(frame.len() as u32).to_be_bytes())?;
    output.write_all(frame)?;
    output.flush()
}

pub struct ActivityReader<R, W> {
    input: R,
    output: W,
    receipt: Option<[u8; 16]>,
    previous: Option<Vec<u64>>,
}

impl<R: Read, W: Write> ActivityReader<R, W> {
    pub fn open(input: R, mut output: W) -> io::Result<Self> {
        send(&mut output, HELLO)?;
        Self::ready(input, output)
    }

    fn ready(mut input: R, output: W) -> io::Result<Self> {
        let frame = receive(&mut input)?;
        if frame[0] != b'H' || frame.len() != HEADER {
            return Err(invalid());
        }
        Ok(Self {
            input,
            output,
            receipt: Some(frame[1..].try_into().map_err(|_| invalid())?),
            previous: None,
        })
    }

    /// Any failure consumes the outstanding receipt. A broken pipe cannot be resumed.
    pub fn read(&mut self) -> io::Result<&[u64]> {
        let last = self.receipt.take().ok_or_else(invalid)?;
        let mut request = [b'R'; HEADER];
        request[1..].copy_from_slice(&last);
        send(&mut self.output, &request)?;
        let frame = receive(&mut self.input)?;
        let values = &frame[HEADER..];
        if frame[0] != b'D'
            || frame[1..HEADER] == last
            || values.len() > 64 * 8
            || !values.len().is_multiple_of(8)
        {
            return Err(invalid());
        }
        let cursors: Vec<_> = values
            .as_chunks::<8>()
            .0
            .iter()
            .map(|v| u64::from_be_bytes(*v))
            .collect();
        if let Some(old) = &self.previous {
            if old.len() != cursors.len() || old.iter().zip(&cursors).any(|(a, b)| a > b) {
                return Err(invalid());
            }
        }
        self.receipt = Some(frame[1..HEADER].try_into().map_err(|_| invalid())?);
        Ok(self.previous.insert(cursors))
    }
}
