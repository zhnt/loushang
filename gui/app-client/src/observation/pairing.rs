//! Single-use Linux rendezvous and stop-and-wait observation transport.
use super::{invalid, receive, send, ActivityReader, ActivitySource, HEADER, HELLO};
use std::io::{self, Read, Write};
use std::os::fd::{AsRawFd, FromRawFd};
use std::os::linux::net::SocketAddrExt;
use std::os::unix::net::{SocketAddr, UnixListener, UnixStream};
use std::time::{Duration, Instant};

const PREFIX: &str = "loushang.activity.v1.";
const TIMEOUT: Duration = Duration::from_secs(5);

pub(super) fn random() -> io::Result<[u8; 16]> {
    let mut bytes = [0; 16];
    getrandom::getrandom(&mut bytes).map_err(|_| invalid())?;
    Ok(bytes)
}

fn admit(stream: &UnixStream, expected: Option<i32>) -> io::Result<i32> {
    let mut identity = libc::ucred {
        pid: 0,
        uid: 0,
        gid: 0,
    };
    let mut size = size_of::<libc::ucred>() as libc::socklen_t;
    // SAFETY: the writable object and its exact size live through getsockopt.
    let result = unsafe {
        libc::getsockopt(
            stream.as_raw_fd(),
            libc::SOL_SOCKET,
            libc::SO_PEERCRED,
            (&mut identity as *mut libc::ucred).cast(),
            &mut size,
        )
    };
    if result != 0 || size as usize != size_of::<libc::ucred>() || identity.pid <= 0
        || identity.pid as u32 == std::process::id()
        || expected.is_some_and(|id| id != identity.pid)
        // SAFETY: geteuid takes no pointers or arguments.
        || identity.uid != unsafe { libc::geteuid() }
    {
        return Err(invalid());
    }
    stream.set_nonblocking(false)?;
    stream.set_write_timeout(Some(TIMEOUT))?;
    Ok(identity.pid)
}

fn dial(code: &str) -> io::Result<UnixStream> {
    dial_code(PREFIX, code).map(|(s, _)| s)
}

pub(super) fn dial_code(prefix: &str, code: &str) -> io::Result<(UnixStream, i32)> {
    let (pid, suffix) = code.split_once('-').ok_or_else(invalid)?;
    let expected = pid.parse::<i32>().map_err(|_| invalid())?;
    if expected <= 0
        || expected.to_string() != pid
        || suffix.len() != 32
        || !suffix
            .bytes()
            .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
    {
        return Err(invalid());
    }
    Ok((
        dial_endpoint(&format!("{prefix}{code}"), expected)?,
        expected,
    ))
}

pub(super) fn dial_endpoint(name: &str, expected: i32) -> io::Result<UnixStream> {
    // SAFETY: sockaddr_un consists entirely of integers. The leading zero
    // selects the abstract namespace and the remaining length is checked.
    let mut addr: libc::sockaddr_un = unsafe { std::mem::zeroed() };
    addr.sun_family = libc::AF_UNIX as _;
    if name.len() >= addr.sun_path.len() {
        return Err(invalid());
    }
    for (to, from) in addr.sun_path[1..].iter_mut().zip(name.bytes()) {
        *to = from as _;
    }
    let len = std::mem::offset_of!(libc::sockaddr_un, sun_path) + 1 + name.len();
    // SAFETY: take ownership only of a successfully created descriptor.
    let fd = unsafe {
        libc::socket(
            libc::AF_UNIX,
            libc::SOCK_STREAM | libc::SOCK_CLOEXEC | libc::SOCK_NONBLOCK,
            0,
        )
    };
    if fd < 0 {
        return Err(io::Error::last_os_error());
    }
    // SAFETY: this is the unique owner of the new stream.
    let stream = unsafe { UnixStream::from_raw_fd(fd) };
    // SAFETY: addr includes the checked address length and outlives the call.
    if unsafe { libc::connect(fd, (&addr as *const libc::sockaddr_un).cast(), len as _) } != 0 {
        return Err(io::Error::last_os_error());
    }
    admit(&stream, Some(expected))?;
    Ok(stream)
}

pub(super) struct Deadline<'a> {
    pub(super) stream: &'a UnixStream,
    pub(super) until: Instant,
}
impl Read for Deadline<'_> {
    fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> {
        self.stream.set_read_timeout(Some(
            self.until
                .checked_duration_since(Instant::now())
                .ok_or_else(invalid)?,
        ))?;
        self.stream.read(buf)
    }
}

pub fn watch(
    alive: impl Fn() -> bool,
    announce: impl FnOnce(String),
    mut show: impl FnMut(&[u64]),
) -> io::Result<()> {
    let (stream, _) = wait_peer(PREFIX, &alive, announce)?;
    let mut reader = ActivityReader::open(
        Deadline {
            stream: &stream,
            until: Instant::now() + TIMEOUT,
        },
        &stream,
    )?;
    while alive() {
        reader.input.until = Instant::now() + TIMEOUT;
        let data = reader.read()?;
        if alive() {
            show(data);
        }
        std::thread::sleep(Duration::from_secs(1));
    }
    Ok(())
}

/// The caller holds both registration and cancellation fences through the
/// nonblocking submission. No controller lock is held during reads or waits.
pub fn share(
    code: &str,
    source: &ActivitySource,
    alive: impl Fn() -> bool,
    authorize: impl Fn(&mut dyn FnMut() -> io::Result<()>) -> io::Result<()>,
) -> io::Result<()> {
    if !alive() {
        return Err(invalid());
    }
    let stream = dial(code)?;
    let mut input = Deadline {
        stream: &stream,
        until: Instant::now() + TIMEOUT,
    };
    if receive(&mut input)? != HELLO {
        return Err(invalid());
    }
    let mut receipt = random()?;
    send(&mut &stream, &[&b"H"[..], &receipt].concat())?;
    let mut previous: Option<Vec<u64>> = None;
    let mut earliest = Instant::now();
    while alive() {
        input.until = Instant::now() + TIMEOUT;
        let request = receive(&mut input)?;
        if request.len() != HEADER || request[0] != b'R' || request[1..] != receipt {
            return Err(invalid());
        }
        std::thread::sleep(earliest.saturating_duration_since(Instant::now()));
        receipt = random()?;
        source.fresh(&alive, |values| {
            if previous.as_ref().is_some_and(|last| {
                last.len() != values.len() || last.iter().zip(values).any(|(a, b)| a > b)
            }) {
                return Err(invalid());
            }
            let mut frame = ((HEADER + values.len() * 8) as u32).to_be_bytes().to_vec();
            frame.push(b'D');
            frame.extend(receipt);
            frame.extend(values.iter().flat_map(|n| n.to_be_bytes()));
            stream.set_nonblocking(true)?;
            authorize(&mut || (&stream).write_all(&frame))?;
            stream.set_nonblocking(false)?;
            previous = Some(values.to_vec());
            Ok(())
        })?;
        earliest = Instant::now() + Duration::from_millis(250);
    }
    Ok(())
}

pub(super) fn wait_peer(
    prefix: &str,
    alive: &impl Fn() -> bool,
    announce: impl FnOnce(String),
) -> io::Result<(UnixStream, i32)> {
    let code = format!(
        "{}-{:032x}",
        std::process::id(),
        u128::from_be_bytes(random()?)
    );
    let listener = UnixListener::bind_addr(&SocketAddr::from_abstract_name(
        format!("{prefix}{code}").as_bytes(),
    )?)?;
    listener.set_nonblocking(true)?;
    announce(code);
    let start = Instant::now();
    let stream = loop {
        if !alive() || start.elapsed() >= Duration::from_secs(120) {
            return Err(invalid());
        }
        match listener.accept() {
            Ok((s, _)) => break s,
            Err(e) if e.kind() == io::ErrorKind::WouldBlock => {
                std::thread::sleep(Duration::from_millis(50))
            }
            Err(e) => return Err(e),
        }
    };
    drop(listener);
    let pid = admit(&stream, None)?;
    Ok((stream, pid))
}
