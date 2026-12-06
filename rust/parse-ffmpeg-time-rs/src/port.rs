//! The Rust port of `app.py`.
//!
//! Port of `parse_ffmpeg_time` (`app.py:43`): find the first `time=HH:MM:SS`
//! in an FFmpeg progress line and return it in seconds, or `None`.

#![forbid(unsafe_code)]

use serde_json::Value;

/// Port of `parse_ffmpeg_time` (`app.py:43`).
pub fn parse_ffmpeg_time(line: Value) -> Result<Value, String> {
    let text = match &line {
        Value::String(text) => text.as_str(),
        other => {
            return Err(format!(
                "TypeError: expected string or bytes-like object, got '{}'",
                python_type_name(other)
            ));
        }
    };

    let Some(captured) = find_time_capture(text) else {
        return Ok(Value::Null);
    };

    let parts: Vec<&str> = captured.split(':').collect();
    let seconds = match parts.len() {
        3 => {
            let hours = parse_int(parts[0])?;
            let minutes = parse_int(parts[1])?;
            let seconds = parse_float(parts[2])?;
            (hours as f64) * 3600.0 + (minutes as f64) * 60.0 + seconds
        }
        2 => {
            let minutes = parse_int(parts[0])?;
            let seconds = parse_float(parts[1])?;
            (minutes as f64) * 60.0 + seconds
        }
        _ => parse_float(parts[0])?,
    };

    Ok(Value::from(seconds))
}

/// `re.search(r"time=([0-9:.]+)", text).group(1)`, including the search
/// restarting after a `time=` that is not followed by a matching character.
fn find_time_capture(text: &str) -> Option<&str> {
    let bytes = text.as_bytes();
    let mut search_from = 0;
    while let Some(rel) = find_subslice(&bytes[search_from..], b"time=") {
        let captured_start = search_from + rel + b"time=".len();
        let mut captured_end = captured_start;
        while captured_end < bytes.len() && is_time_char(bytes[captured_end]) {
            captured_end += 1;
        }
        if captured_end > captured_start {
            return text.get(captured_start..captured_end);
        }
        search_from += rel + 1;
    }
    None
}

fn find_subslice(haystack: &[u8], needle: &[u8]) -> Option<usize> {
    if needle.is_empty() || haystack.len() < needle.len() {
        return None;
    }
    haystack
        .windows(needle.len())
        .position(|window| window == needle)
}

fn is_time_char(byte: u8) -> bool {
    byte.is_ascii_digit() || byte == b':' || byte == b'.'
}

fn parse_int(part: &str) -> Result<i64, String> {
    part.parse::<i64>()
        .map_err(|_| format!("ValueError: invalid literal for int() with base 10: '{part}'"))
}

fn parse_float(part: &str) -> Result<f64, String> {
    part.parse::<f64>()
        .map_err(|_| format!("could not convert string to float: '{part}'"))
}

fn python_type_name(value: &Value) -> &'static str {
    match value {
        Value::Null => "NoneType",
        Value::Bool(_) => "bool",
        Value::Number(number) if number.is_f64() => "float",
        Value::Number(_) => "int",
        Value::String(_) => "str",
        Value::Array(_) => "list",
        Value::Object(_) => "dict",
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn parse(line: &str) -> Value {
        parse_ffmpeg_time(json!(line)).expect("string input is accepted")
    }

    #[test]
    fn parses_hours_minutes_seconds() {
        assert_eq!(
            parse("frame=1 time=01:02:03.5 speed=1x").as_f64(),
            Some(3723.5)
        );
    }

    #[test]
    fn parses_minutes_seconds() {
        assert_eq!(parse("time=01:30.5 bitrate=500k").as_f64(), Some(90.5));
    }

    #[test]
    fn parses_seconds_only() {
        assert_eq!(parse("time=45.2").as_f64(), Some(45.2));
    }

    #[test]
    fn returns_none_without_a_time() {
        assert!(parse("Stream #0:0: Video: h264").is_null());
    }

    #[test]
    fn restarts_after_a_time_prefix_without_a_value() {
        assert_eq!(parse("time=abc time=1.5").as_f64(), Some(1.5));
    }

    #[test]
    fn rejects_non_strings_like_the_original() {
        let err = parse_ffmpeg_time(json!(null)).expect_err("None is not a string");
        assert_eq!(
            err,
            "TypeError: expected string or bytes-like object, got 'NoneType'"
        );
    }

    #[test]
    fn reports_int_conversion_errors() {
        let err = parse_ffmpeg_time(json!("time=.:.")).expect_err("'.' is not an int");
        assert_eq!(
            err,
            "ValueError: invalid literal for int() with base 10: '.'"
        );
    }
}
