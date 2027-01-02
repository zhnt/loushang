//! A single explicit transfer uses its own local stream and no activity subscription.
use super::{
    invalid,
    pairing::random,
    receive_at_least, send,
    service::{service, Source},
};
use std::{
    io::{self, Read},
    os::unix::net::UnixStream,
    sync::Arc,
    time::{Duration, Instant},
};

pub(crate) type Live = Arc<dyn Fn() -> bool + Send + Sync>;
pub(crate) type Consent = Arc<dyn Fn(i32, &str) -> bool + Send + Sync>;

#[derive(Clone)]
pub(crate) struct Receipt {
    pub code: String,
    pub live: Live,
    pub consent: Consent,
}

struct Waiting<'a> {
    socket: &'a UnixStream,
    live: &'a dyn Fn() -> bool,
    until: Instant,
}
impl Read for Waiting<'_> {
    fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> {
        while Instant::now() < self.until && (self.live)() {
            match self.socket.read(buf) {
                Err(e)
                    if matches!(
                        e.kind(),
                        io::ErrorKind::TimedOut | io::ErrorKind::WouldBlock
                    ) =>
                {
                    continue
                }
                result => return result,
            }
        }
        Err(invalid())
    }
}
fn frame(socket: &UnixStream, live: &dyn Fn() -> bool, seconds: u64) -> io::Result<Vec<u8>> {
    socket.set_read_timeout(Some(Duration::from_millis(250)))?;
    receive_at_least(
        &mut Waiting {
            socket,
            live,
            until: Instant::now() + Duration::from_secs(seconds),
        },
        1,
    )
}
fn prompt(socket: &UnixStream, live: &dyn Fn() -> bool, seconds: u64) -> io::Result<(i32, String)> {
    let data = frame(socket, live, seconds)?;
    if data.len() < 6 || data.len() > 69 || data[0] != b'P' {
        return Err(invalid());
    }
    let pid = i32::from_be_bytes(data[1..5].try_into().map_err(|_| invalid())?);
    if pid <= 0
        || !data[5].is_ascii_alphanumeric()
        || !data[5..]
            .iter()
            .all(|b| b.is_ascii_alphanumeric() || b"._-".contains(b))
    {
        return Err(invalid());
    }
    Ok((
        pid,
        String::from_utf8(data[5..].to_owned()).map_err(|_| invalid())?,
    ))
}
pub(crate) fn give(
    source: &Source,
    live: impl Fn() -> bool,
    show: impl FnOnce(String),
    approve: impl FnOnce(i32, &str) -> bool,
) -> io::Result<()> {
    let intro = source.introduction.ok_or_else(invalid)?;
    let (id, generation) = source.attachment.as_ref().ok_or_else(invalid)?;
    let mut stream = service(&intro)?;
    let reg = random()?;
    send(
        &mut stream,
        &[
            &b"G1"[..],
            &intro[20..],
            &reg,
            &generation.to_be_bytes(),
            id.as_bytes(),
        ]
        .concat(),
    )?;
    let reply = frame(&stream, &live, 5)?;
    if reply.len() != 17 || reply[0] != b'T' {
        return Err(invalid());
    }
    let value = u128::from_be_bytes(reply[1..].try_into().map_err(|_| invalid())?);
    show(format!("T1-{value:032x}"));
    let (pid, name) = prompt(&stream, &live, 177)?;
    if !approve(pid, &name) {
        return Err(invalid());
    }
    send(&mut stream, &[&b"Y"[..], &reg].concat())?;
    // Revocation of the old view is expected before the acknowledgement.
    if frame(&stream, &|| true, 22)? != b"K" {
        return Err(invalid());
    }
    Ok(())
}
pub(crate) fn receive(receipt: &Receipt, intro: [u8; 52]) -> io::Result<String> {
    let code = receipt.code.strip_prefix("T1-").ok_or_else(invalid)?;
    if code.len() != 32
        || !code
            .bytes()
            .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
    {
        return Err(invalid());
    }
    let locator = u128::from_str_radix(code, 16)
        .map_err(|_| invalid())?
        .to_be_bytes();
    let mut stream = service(&intro)?;
    let reg = random()?;
    send(
        &mut stream,
        &[&b"J1"[..], &intro[20..], &reg, &locator].concat(),
    )?;
    let (pid, name) = prompt(&stream, receipt.live.as_ref(), 5)?;
    if !(receipt.consent)(pid, &name) || !(receipt.live)() {
        return Err(invalid());
    }
    send(&mut stream, &[&b"Y"[..], &reg].concat())?;
    if frame(&stream, receipt.live.as_ref(), 56)? != [&b"A"[..], name.as_bytes()].concat()
        || !(receipt.live)()
    {
        return Err(invalid());
    }
    Ok(name)
}
