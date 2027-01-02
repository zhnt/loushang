//! Explicit activity/1 pairing. After consent the peers only talk to the service.
use super::pairing::{dial_code, dial_endpoint, random, wait_peer, Deadline};
use super::{invalid, receive_at_least, send, ActivityReader};
use std::io::{self, Read, Write};
use std::os::unix::net::UnixStream;
use std::time::{Duration, Instant};

const PREFIX: &str = "loushang.activity.service.1.";
const IO: Duration = Duration::from_secs(5);
const CONSENT: Duration = Duration::from_secs(55);
const RENEW: Duration = Duration::from_secs(4);

#[cfg(feature = "frontend")]
#[derive(Default, Clone, PartialEq)]
pub(crate) struct Source {
    pub(crate) introduction: Option<[u8; 52]>,
    pub(crate) attachment: Option<(String, u64)>,
}

fn input(stream: &UnixStream, until: Instant) -> Deadline<'_> {
    Deadline { stream, until }
}
pub(super) fn service(intro: &[u8; 52]) -> io::Result<UnixStream> {
    let pid = i32::from_be_bytes(intro[..4].try_into().map_err(|_| invalid())?);
    let address = u128::from_be_bytes(intro[4..20].try_into().map_err(|_| invalid())?);
    dial_endpoint(&format!("loushang.service.activity.1.{address:032x}"), pid)
}
fn request(mut stream: &UnixStream, data: &[u8]) -> io::Result<Vec<u8>> {
    send(&mut stream, data)?;
    receive_at_least(&mut input(stream, Instant::now() + IO), 1)
}
fn ack(stream: &UnixStream, data: &[u8]) -> io::Result<()> {
    if request(stream, data)? != b"K" {
        return Err(invalid());
    }
    Ok(())
}
fn check(peer: &UnixStream, until: Instant, alive: &impl Fn() -> bool) -> io::Result<()> {
    peer.set_nonblocking(true)?;
    let result = (&*peer).read(&mut [0]);
    peer.set_nonblocking(false)?;
    if !matches!(result,Err(e) if e.kind()==io::ErrorKind::WouldBlock)
        || Instant::now() >= until
        || !alive()
    {
        return Err(invalid());
    }
    Ok(())
}
fn maintain(
    stream: &UnixStream,
    registration: [u8; 16],
    alive: &impl Fn() -> bool,
    mut tick: impl FnMut() -> io::Result<()>,
) -> io::Result<()> {
    let mut next = Instant::now() + RENEW;
    while alive() {
        if Instant::now() >= next {
            ack(stream, &[&b"L"[..], &registration].concat())?;
            next = Instant::now() + RENEW;
        }
        if alive() {
            tick()?;
        }
        std::thread::sleep(Duration::from_secs(1));
    }
    ack(stream, b"X")
}

/// Confirm only after displaying the local peer process and read-only scope.
pub fn watch(
    alive: impl Fn() -> bool,
    announce: impl FnOnce(String),
    consent: impl FnOnce(i32, Instant) -> bool,
    mut show: impl FnMut(&[u64]),
) -> io::Result<()> {
    let (mut peer, pid) = wait_peer(PREFIX, &alive, |code| announce(format!("S1-{code}")))?;
    let until = Instant::now() + CONSENT;
    let registration = random()?;
    peer.write_all(&[&b"S1"[..], &registration].concat())?;
    let mut intro = [0; 52];
    input(&peer, Instant::now() + IO).read_exact(&mut intro)?;
    if !consent(pid, until) {
        return Err(invalid());
    }
    check(&peer, until, &alive)?;
    let stream = service(&intro)?;
    let answer = request(&stream, &[&b"O1"[..], &intro[20..], &registration].concat())?;
    if answer.len() != 17 || answer[0] != b'C' {
        return Err(invalid());
    }
    peer.write_all(&answer[1..])?;
    let mut ok = [0];
    input(&peer, until).read_exact(&mut ok)?;
    if &ok != b"K" {
        return Err(invalid());
    }
    drop(peer);
    let mut reader =
        ActivityReader::ready(input(&stream, until.min(Instant::now() + IO)), &stream)?;
    maintain(&stream, registration, &alive, || {
        reader.input.until = Instant::now() + IO;
        let values = reader.read()?;
        if alive() {
            show(values)
        }
        Ok(())
    })
}

#[cfg(feature = "frontend")]
pub(crate) fn share(
    code: &str,
    source: &Source,
    alive: impl Fn() -> bool,
    consent: impl FnOnce(i32, Instant) -> bool,
    started: impl FnOnce(i32),
) -> io::Result<()> {
    let intro = source.introduction.ok_or_else(invalid)?;
    let (attachment, generation) = source.attachment.as_ref().ok_or_else(invalid)?;
    let (mut peer, pid) = dial_code(PREFIX, code.strip_prefix("S1-").ok_or_else(invalid)?)?;
    let until = Instant::now() + CONSENT;
    let mut hello = [0; 18];
    input(&peer, Instant::now() + IO).read_exact(&mut hello)?;
    if &hello[..2] != b"S1" || !alive() {
        return Err(invalid());
    }
    let stream = service(&intro)?;
    let registration = random()?;
    let answer = request(
        &stream,
        &[
            &b"M1"[..],
            &intro[20..],
            &pid.to_be_bytes(),
            &registration,
            &hello[2..],
            &generation.to_be_bytes(),
            attachment.as_bytes(),
        ]
        .concat(),
    )?;
    if answer.len() != 33 || answer[0] != b'I' {
        return Err(invalid());
    }
    peer.write_all(&[&intro[..20], &answer[1..]].concat())?;
    let mut challenge = [b'Y'; 17];
    input(&peer, until).read_exact(&mut challenge[1..])?;
    if !consent(pid, until) {
        return Err(invalid());
    }
    check(&peer, until, &alive)?;
    ack(&stream, &challenge)?;
    if !alive() {
        return Err(invalid());
    }
    peer.write_all(b"K")?;
    drop(peer);
    started(pid);
    maintain(&stream, registration, &alive, || Ok(()))
}
