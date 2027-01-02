//! Explicit offline driver. Control requests arrive from the test on stdin.
//! Only AppClient owns the application connection and the read loop.
use loushang_app_client::{
    read_stop::ReadStop, AppClient, AppTarget, ConnectionOptions, ControlCommand, ControlResult,
    InteractionOutcome,
};
use serde_json::{json, Value};
use std::{io::BufRead, path::Path, sync::mpsc, thread, time::Duration};

fn controls(session_id: String, tx: mpsc::Sender<ControlCommand>) -> Result<(), ()> {
    for line in std::io::stdin().lock().lines() {
        let input: Value = serde_json::from_str(&line.map_err(|_| ())?).map_err(|_| ())?;
        let (reply, receive) = mpsc::sync_channel(1);
        let id = input["id"].as_str().ok_or(())?.to_owned();
        let command = match input["op"].as_str().ok_or(())? {
            "submit" => ControlCommand::Submit {
                session_id: session_id.clone(),
                submission_id: id,
                text: input["text"].as_str().ok_or(())?.to_owned(),
                resource_refs: Vec::new(),
                reply,
            },
            op @ ("approve" | "deny") => ControlCommand::RespondInteraction {
                session_id: session_id.clone(),
                interaction_id: id,
                outcome: if op == "approve" {
                    InteractionOutcome::Approve
                } else {
                    InteractionOutcome::Deny
                },
                reply,
            },
            _ => return Err(()),
        };
        tx.send(command).map_err(|_| ())?;
        let answer = receive
            .recv_timeout(Duration::from_secs(15))
            .map_err(|_| ())??;
        let kind = match answer {
            ControlResult::Accepted => "answered",
            ControlResult::Submitted(_) => "submitted",
            ControlResult::Rejected(reason) => {
                eprintln!("Control rejected {reason}");
                return Err(());
            }
            _ => return Err(()),
        };
        println!("{}", json!({"ack":kind}));
    }
    Ok(())
}

fn main() -> Result<(), ()> {
    let args: Vec<_> = std::env::args().collect();
    let session = args[3].clone();
    let stop = ReadStop::default();
    let finish = stop.clone();
    let (tx, rx) = mpsc::channel();
    let worker = thread::spawn(move || {
        let result = controls(session, tx);
        finish.request();
        result
    });
    let client = AppClient::default();
    let result = client.run_stream(
        ConnectionOptions {
            target: AppTarget::Local(Path::new(&args[1])),
            timeout: Duration::from_secs(5),
            cancel: None,
            attach: true,
            prepare_default_session: false,
            workspace_scope: None,
            mux_name: &args[2],
            stop: Some(stop),
            control_commands: Some(&rx),
        },
        1,
        &mut |initial| {
            println!("{}", json!({"initial":initial}));
            Ok(())
        },
        &mut |round| {
            println!("{}", json!({"round":round}));
            Ok(())
        },
        &mut |_| Ok(()),
        &mut || Ok(true),
    );
    if result.is_err() {
        eprintln!("AppClient {}", client.failure_code());
        return Err(());
    }
    worker.join().map_err(|_| ())?
}
