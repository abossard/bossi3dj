use rosc::{OscPacket, OscType};
use serde::Serialize;
use std::collections::{HashSet, VecDeque};

pub const MAX_QUEUED_MESSAGES: usize = 4096;
const MAX_LOGGED_BAD_ADDRS: usize = 1024;

#[derive(Debug, Clone, PartialEq, Serialize)]
#[serde(untagged)]
pub enum OscValue {
    Float(f64),
    Int(i64),
    Bool(bool),
}

#[derive(Debug, Clone, PartialEq, Serialize)]
pub struct OscEvent {
    pub addr: String,
    pub args: Vec<OscValue>,
    pub rx_ms: f64,
}

#[derive(Debug, Clone, PartialEq, Serialize)]
#[serde(tag = "op", rename_all = "snake_case")]
pub enum PageCommand {
    Set {
        addr: String,
        value: f64,
        #[serde(skip_serializing_if = "Option::is_none")]
        hold: Option<bool>,
        rx_ms: f64,
    },
    Hold {
        #[serde(skip_serializing_if = "Option::is_none")]
        addr: Option<String>,
        on: bool,
        rx_ms: f64,
    },
    Fire {
        addr: String,
        strength: f64,
        rx_ms: f64,
    },
    Defaults {
        rx_ms: f64,
    },
}

#[derive(Debug, Clone, PartialEq, Serialize)]
#[serde(untagged)]
pub enum SlotEvent {
    Osc(OscEvent),
    Page(PageCommand),
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct DroppedOscMessage {
    pub addr: String,
    pub reason: String,
}

#[derive(Debug, Default)]
pub struct DecodedPacket {
    pub events: Vec<OscEvent>,
    pub dropped: Vec<DroppedOscMessage>,
}

#[derive(Debug, Default)]
pub struct OscDropLogger {
    seen: HashSet<String>,
}

impl OscDropLogger {
    pub fn should_log(&mut self, addr: &str) -> bool {
        if self.seen.contains(addr) {
            return false;
        }
        if self.seen.len() < MAX_LOGGED_BAD_ADDRS {
            self.seen.insert(addr.to_string());
        }
        true
    }
}

/// Bounded FIFO queue unifying decoded OSC messages and page control commands in arrival order.
/// When full, pushing drops the oldest entry and increments the drop count.
/// Messages arriving before the page starts pulling stay buffered (up to the bound) for the first `take`.
#[derive(Debug)]
pub struct OscQueue {
    max_len: usize,
    pending: VecDeque<SlotEvent>,
    dropped: u64,
}

impl Default for OscQueue {
    fn default() -> Self {
        Self::new()
    }
}

impl OscQueue {
    pub fn new() -> Self {
        Self::with_limit(MAX_QUEUED_MESSAGES)
    }

    pub fn with_limit(max_len: usize) -> Self {
        Self {
            max_len,
            pending: VecDeque::with_capacity(max_len.min(256)),
            dropped: 0,
        }
    }

    #[cfg(test)]
    pub fn len(&self) -> usize {
        self.pending.len()
    }

    #[cfg(test)]
    pub fn is_empty(&self) -> bool {
        self.pending.is_empty()
    }

    #[cfg(test)]
    pub fn dropped_count(&self) -> u64 {
        self.dropped
    }

    fn push_slot_event(&mut self, ev: SlotEvent) -> u64 {
        if self.max_len == 0 {
            self.dropped += 1;
            return 1;
        }
        let mut dropped_now = 0u64;
        if self.pending.len() >= self.max_len {
            self.pending.pop_front();
            self.dropped += 1;
            dropped_now = 1;
        }
        self.pending.push_back(ev);
        dropped_now
    }

    pub fn push(&mut self, events: impl IntoIterator<Item = OscEvent>) -> u64 {
        let mut dropped_now = 0u64;
        for ev in events {
            dropped_now += self.push_slot_event(SlotEvent::Osc(ev));
        }
        dropped_now
    }

    pub fn push_page(&mut self, cmd: PageCommand) -> u64 {
        self.push_slot_event(SlotEvent::Page(cmd))
    }

    pub fn clear(&mut self) {
        self.pending.clear();
    }

    pub fn take(&mut self) -> Vec<SlotEvent> {
        self.pending.drain(..).collect()
    }
}

fn read_padded_cstr(bytes: &[u8]) -> Option<(&str, usize)> {
    let nul = bytes.iter().position(|&b| b == 0)?;
    let s = std::str::from_utf8(&bytes[..nul]).ok()?;
    let next = (nul + 4) & !3;
    if next > bytes.len() {
        return None;
    }
    Some((s, next))
}

fn convert_arg(arg: OscType) -> Result<OscValue, &'static str> {
    match arg {
        OscType::Float(v) => Ok(OscValue::Float(v as f64)),
        OscType::Int(v) => Ok(OscValue::Int(v as i64)),
        OscType::Bool(v) => Ok(OscValue::Bool(v)),
        OscType::Double(_) => Err("d"),
        OscType::Long(_) => Err("h"),
        OscType::String(_) => Err("s"),
        OscType::Blob(_) => Err("b"),
        OscType::Time(_) => Err("t"),
        OscType::Char(_) => Err("c"),
        OscType::Color(_) => Err("r"),
        OscType::Midi(_) => Err("m"),
        OscType::Nil => Err("N"),
        OscType::Inf => Err("I"),
        OscType::Array(_) => Err("[]"),
    }
}

fn decode_single_message(bytes: &[u8], rx_ms: f64, out: &mut DecodedPacket) {
    let Some((addr, after_addr)) = read_padded_cstr(bytes) else {
        out.dropped.push(DroppedOscMessage {
            addr: "<malformed>".to_string(),
            reason: "unterminated or non-UTF8 OSC address".to_string(),
        });
        return;
    };

    if after_addr < bytes.len() && bytes[after_addr] == b',' {
        let Some((tags, _)) = read_padded_cstr(&bytes[after_addr..]) else {
            out.dropped.push(DroppedOscMessage {
                addr: addr.to_string(),
                reason: "unterminated OSC type tag string".to_string(),
            });
            return;
        };
        for ch in tags[1..].chars() {
            if !matches!(ch, 'f' | 'i' | 'T' | 'F') {
                out.dropped.push(DroppedOscMessage {
                    addr: addr.to_string(),
                    reason: format!("unknown/unsupported OSC type tag '{ch}' in '{tags}'"),
                });
                return;
            }
        }
    }

    match rosc::decoder::decode_udp(bytes) {
        Ok((_, OscPacket::Message(msg))) => {
            let mut converted = Vec::with_capacity(msg.args.len());
            for arg in msg.args {
                match convert_arg(arg) {
                    Ok(v) => converted.push(v),
                    Err(tag) => {
                        out.dropped.push(DroppedOscMessage {
                            addr: msg.addr,
                            reason: format!("unsupported OSC argument type '{tag}'"),
                        });
                        return;
                    }
                }
            }
            out.events.push(OscEvent {
                addr: msg.addr,
                args: converted,
                rx_ms,
            });
        }
        Ok((_, OscPacket::Bundle(_))) => {
            out.dropped.push(DroppedOscMessage {
                addr: addr.to_string(),
                reason: "unexpected bundle in message decoder".to_string(),
            });
        }
        Err(err) => {
            out.dropped.push(DroppedOscMessage {
                addr: addr.to_string(),
                reason: format!("osc decode failed: {err}"),
            });
        }
    }
}

fn decode_element(bytes: &[u8], rx_ms: f64, depth: usize, out: &mut DecodedPacket) {
    if depth > 8 {
        out.dropped.push(DroppedOscMessage {
            addr: "#bundle".to_string(),
            reason: "OSC bundle nesting too deep".to_string(),
        });
        return;
    }

    if bytes.starts_with(b"#bundle\0") {
        if bytes.len() < 16 {
            out.dropped.push(DroppedOscMessage {
                addr: "#bundle".to_string(),
                reason: "truncated OSC bundle header".to_string(),
            });
            return;
        }
        let mut pos = 16;
        while pos + 4 <= bytes.len() {
            let elem_len = i32::from_be_bytes([
                bytes[pos],
                bytes[pos + 1],
                bytes[pos + 2],
                bytes[pos + 3],
            ]);
            pos += 4;
            if elem_len < 0 || pos + (elem_len as usize) > bytes.len() {
                out.dropped.push(DroppedOscMessage {
                    addr: "#bundle".to_string(),
                    reason: format!("invalid OSC bundle element length {elem_len}"),
                });
                break;
            }
            let end = pos + (elem_len as usize);
            decode_element(&bytes[pos..end], rx_ms, depth + 1, out);
            pos = end;
        }
        return;
    }

    decode_single_message(bytes, rx_ms, out);
}

pub fn decode_osc_packet(bytes: &[u8], rx_ms: f64) -> DecodedPacket {
    let mut out = DecodedPacket::default();
    if !bytes.is_empty() {
        decode_element(bytes, rx_ms, 0, &mut out);
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    use rosc::{encoder, OscBundle, OscMessage, OscTime};

    fn encode_padded(s: &str) -> Vec<u8> {
        let mut v = s.as_bytes().to_vec();
        v.push(0);
        while v.len() % 4 != 0 {
            v.push(0);
        }
        v
    }

    #[test]
    fn decodes_message_types_f_i_t_f() {
        let msg = OscPacket::Message(OscMessage {
            addr: "/vj/level".to_string(),
            args: vec![
                OscType::Float(0.75),
                OscType::Int(42),
                OscType::Bool(true),
                OscType::Bool(false),
            ],
        });
        let raw = encoder::encode(&msg).unwrap();
        let decoded = decode_osc_packet(&raw, 123.45);
        assert!(decoded.dropped.is_empty());
        assert_eq!(decoded.events.len(), 1);
        assert_eq!(decoded.events[0].addr, "/vj/level");
        assert_eq!(decoded.events[0].rx_ms, 123.45);
        assert_eq!(
            decoded.events[0].args,
            vec![
                OscValue::Float(0.75),
                OscValue::Int(42),
                OscValue::Bool(true),
                OscValue::Bool(false),
            ]
        );
    }

    #[test]
    fn decodes_nested_bundles() {
        let inner = OscPacket::Bundle(OscBundle {
            timetag: OscTime {
                seconds: 0,
                fractional: 1,
            },
            content: vec![OscPacket::Message(OscMessage {
                addr: "/vj/level".to_string(),
                args: vec![OscType::Float(1.0)],
            })],
        });
        let outer = OscPacket::Bundle(OscBundle {
            timetag: OscTime {
                seconds: 0,
                fractional: 1,
            },
            content: vec![
                OscPacket::Message(OscMessage {
                    addr: "/vj/beat".to_string(),
                    args: vec![OscType::Bool(true)],
                }),
                inner,
            ],
        });
        let raw = encoder::encode(&outer).unwrap();
        let decoded = decode_osc_packet(&raw, 55.0);
        assert!(decoded.dropped.is_empty());
        assert_eq!(decoded.events.len(), 2);
        assert_eq!(decoded.events[0].addr, "/vj/beat");
        assert_eq!(decoded.events[1].addr, "/vj/level");
    }

    #[test]
    fn drops_whole_message_on_unknown_or_unsupported_type_tags_without_shifting() {
        let cases: Vec<(&str, Vec<u8>)> = vec![
            (
                "/vj/unknown_wire",
                [
                    encode_padded("/vj/unknown_wire"),
                    encode_padded(",xf"),
                    1.0f32.to_be_bytes().to_vec(),
                ]
                .concat(),
            ),
            (
                "/vj/blob_then_float",
                encoder::encode(&OscPacket::Message(OscMessage {
                    addr: "/vj/blob_then_float".to_string(),
                    args: vec![OscType::Blob(vec![1, 2, 3]), OscType::Float(0.9)],
                }))
                .unwrap(),
            ),
            (
                "/vj/string_then_float",
                encoder::encode(&OscPacket::Message(OscMessage {
                    addr: "/vj/string_then_float".to_string(),
                    args: vec![OscType::String("abc".to_string()), OscType::Float(0.5)],
                }))
                .unwrap(),
            ),
            (
                "/vj/nil_then_int",
                encoder::encode(&OscPacket::Message(OscMessage {
                    addr: "/vj/nil_then_int".to_string(),
                    args: vec![OscType::Nil, OscType::Int(7)],
                }))
                .unwrap(),
            ),
        ];

        let mut logger = OscDropLogger::default();
        for (addr, raw) in cases {
            let decoded = decode_osc_packet(&raw, 10.0);
            assert!(
                decoded.events.is_empty(),
                "expected whole message dropped for {addr}, got {:?}",
                decoded.events
            );
            assert_eq!(decoded.dropped.len(), 1);
            assert_eq!(decoded.dropped[0].addr, addr);
            assert!(logger.should_log(&decoded.dropped[0].addr));
            assert!(!logger.should_log(&decoded.dropped[0].addr));
        }
    }

    #[test]
    fn bundle_keeps_valid_messages_when_sibling_has_unknown_tag() {
        let bad = [
            encode_padded("/vj/bad"),
            encode_padded(",zf"),
            0.5f32.to_be_bytes().to_vec(),
        ]
        .concat();
        let good = encoder::encode(&OscPacket::Message(OscMessage {
            addr: "/vj/level".to_string(),
            args: vec![OscType::Float(0.8)],
        }))
        .unwrap();

        let mut bundle = b"#bundle\0".to_vec();
        bundle.extend_from_slice(&[0, 0, 0, 0, 0, 0, 0, 1]);
        bundle.extend_from_slice(&(bad.len() as i32).to_be_bytes());
        bundle.extend_from_slice(&bad);
        bundle.extend_from_slice(&(good.len() as i32).to_be_bytes());
        bundle.extend_from_slice(&good);

        let decoded = decode_osc_packet(&bundle, 99.0);
        assert_eq!(decoded.dropped.len(), 1);
        assert_eq!(decoded.dropped[0].addr, "/vj/bad");
        assert_eq!(decoded.events.len(), 1);
        assert_eq!(decoded.events[0].addr, "/vj/level");
    }

    #[test]
    fn queue_preserves_arrival_order_and_startup_buffer() {
        let mut q = OscQueue::new();
        let startup = vec![
            OscEvent {
                addr: "/vj/level".into(),
                args: vec![OscValue::Float(0.1)],
                rx_ms: 1.0,
            },
            OscEvent {
                addr: "/vj/beat".into(),
                args: vec![OscValue::Bool(true)],
                rx_ms: 2.0,
            },
            OscEvent {
                addr: "/vj/level".into(),
                args: vec![OscValue::Float(0.9)],
                rx_ms: 3.0,
            },
        ];
        assert_eq!(q.push(startup.clone()), 0);

        let first = q.take();
        let want_startup: Vec<SlotEvent> = startup.into_iter().map(SlotEvent::Osc).collect();
        assert_eq!(first, want_startup);
        assert!(q.is_empty());
        assert!(q.take().is_empty());

        let next = vec![
            OscEvent {
                addr: "/vj/level".into(),
                args: vec![OscValue::Float(0.2)],
                rx_ms: 10.0,
            },
            OscEvent {
                addr: "/vj/level".into(),
                args: vec![OscValue::Float(0.7)],
                rx_ms: 11.0,
            },
        ];
        assert_eq!(q.push(next.clone()), 0);
        let want_next: Vec<SlotEvent> = next.into_iter().map(SlotEvent::Osc).collect();
        assert_eq!(q.take(), want_next);
    }

    #[test]
    fn queue_preserves_interleaved_osc_and_page_commands_and_clears() {
        let mut q = OscQueue::new();
        q.push(vec![OscEvent {
            addr: "/vj/level".into(),
            args: vec![OscValue::Float(0.2)],
            rx_ms: 1.0,
        }]);
        q.push_page(PageCommand::Set {
            addr: "/vj/level".into(),
            value: 0.9,
            hold: Some(true),
            rx_ms: 2.0,
        });
        q.push(vec![OscEvent {
            addr: "/vj/level".into(),
            args: vec![OscValue::Float(0.3)],
            rx_ms: 3.0,
        }]);
        q.push_page(PageCommand::Fire {
            addr: "/vj/shock".into(),
            strength: 1.2,
            rx_ms: 4.0,
        });

        let batch = q.take();
        assert_eq!(batch.len(), 4);
        let v = serde_json::to_value(&batch).unwrap();
        assert_eq!(v[0]["addr"], "/vj/level");
        assert!(v[0].get("op").is_none());
        assert_eq!(v[1]["op"], "set");
        assert_eq!(v[1]["hold"], true);
        assert_eq!(v[2]["addr"], "/vj/level");
        assert_eq!(v[3]["op"], "fire");
        assert_eq!(v[3]["strength"], 1.2);

        q.push_page(PageCommand::Defaults { rx_ms: 5.0 });
        q.clear();
        assert!(q.is_empty());
    }

    #[test]
    fn queue_bound_drops_oldest_and_counts_drops() {
        for (limit, overflow) in [(3usize, 2usize), (MAX_QUEUED_MESSAGES, 50usize)] {
            let mut q = if limit == MAX_QUEUED_MESSAGES {
                OscQueue::new()
            } else {
                OscQueue::with_limit(limit)
            };
            let total = limit + overflow;
            let events: Vec<OscEvent> = (0..total)
                .map(|i| OscEvent {
                    addr: "/vj/level".into(),
                    args: vec![OscValue::Int(i as i64)],
                    rx_ms: i as f64,
                })
                .collect();

            let dropped_now = q.push(events);
            assert_eq!(dropped_now, overflow as u64);
            assert_eq!(q.dropped_count(), overflow as u64);
            assert_eq!(q.len(), limit);

            let taken = q.take();
            assert_eq!(taken.len(), limit);
            match taken.first().unwrap() {
                SlotEvent::Osc(ev) => {
                    assert_eq!(ev.args, vec![OscValue::Int(overflow as i64)]);
                    assert_eq!(ev.rx_ms, overflow as f64);
                }
                _ => panic!("expected Osc event"),
            }
            match taken.last().unwrap() {
                SlotEvent::Osc(ev) => {
                    assert_eq!(ev.args, vec![OscValue::Int((total - 1) as i64)]);
                    assert_eq!(ev.rx_ms, (total - 1) as f64);
                }
                _ => panic!("expected Osc event"),
            }
            assert!(q.is_empty());
            assert_eq!(q.dropped_count(), overflow as u64);
        }
    }

    #[test]
    fn queue_keeps_one_then_zero_pulse_in_single_batch() {
        for addr in ["/vj/shock", "/vj/meteor", "/vj/hit"] {
            // Separate packets arriving inside one frame before osc_take.
            let mut q = OscQueue::new();
            q.push(vec![OscEvent {
                addr: addr.into(),
                args: vec![OscValue::Float(1.0)],
                rx_ms: 100.0,
            }]);
            q.push(vec![OscEvent {
                addr: addr.into(),
                args: vec![OscValue::Float(0.0)],
                rx_ms: 102.5,
            }]);
            let batch = q.take();
            assert_eq!(batch.len(), 2);
            assert_eq!(
                batch[0],
                SlotEvent::Osc(OscEvent {
                    addr: addr.into(),
                    args: vec![OscValue::Float(1.0)],
                    rx_ms: 100.0,
                })
            );
            assert_eq!(
                batch[1],
                SlotEvent::Osc(OscEvent {
                    addr: addr.into(),
                    args: vec![OscValue::Float(0.0)],
                    rx_ms: 102.5,
                })
            );

            // Single OSC bundle carrying 1 then 0 decoded and queued together.
            let bundle = OscPacket::Bundle(OscBundle {
                timetag: OscTime {
                    seconds: 0,
                    fractional: 1,
                },
                content: vec![
                    OscPacket::Message(OscMessage {
                        addr: addr.into(),
                        args: vec![OscType::Float(1.0)],
                    }),
                    OscPacket::Message(OscMessage {
                        addr: addr.into(),
                        args: vec![OscType::Float(0.0)],
                    }),
                ],
            });
            let raw = encoder::encode(&bundle).unwrap();
            let decoded = decode_osc_packet(&raw, 200.0);
            assert!(decoded.dropped.is_empty());
            q.push(decoded.events);
            let bundle_batch = q.take();
            assert_eq!(bundle_batch.len(), 2);
            assert!(matches!(&bundle_batch[0], SlotEvent::Osc(e) if e.args == vec![OscValue::Float(1.0)]));
            assert!(matches!(&bundle_batch[1], SlotEvent::Osc(e) if e.args == vec![OscValue::Float(0.0)]));
        }
    }
}
