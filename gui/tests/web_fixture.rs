//! Prepare an offline conversation in the managed fixture, without submitting a turn.
use loushang_app_client::frontend::Backend;
fn main() {
    let backend = Backend::new(std::env::current_dir().unwrap());
    let value=backend.call(r#"{"operation":"workspace","action":"create-chat","path":null,"title":"Browser fixture"}"#.parse().unwrap()).unwrap();
    assert!(value["sessionId"].is_string());
}
