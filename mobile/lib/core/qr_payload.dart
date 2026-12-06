import 'dart:convert';

import 'constants.dart';
import 'server_config.dart';

/// Version of the JSON payload produced by the desktop QR code.
const int joinPayloadVersion = 1;

final RegExp _accessCodePattern = RegExp(r'^[A-Za-z0-9]+$');

/// Result of scanning a join QR code: the access code and, optionally, the server to use.
class JoinPayload {
  const JoinPayload({required this.code, this.serverUrl});

  final String code;
  final String? serverUrl;
}

/// Parses a QR value. Accepts the JSON payload {"v":1,"code":"...","server_url":"..."}
/// or a raw access code of the configured length. Returns null when the value is not usable.
JoinPayload? parseJoinPayload(String raw) {
  final value = raw.trim();
  if (value.isEmpty) return null;
  if (value.startsWith('{')) return _parseJson(value);
  final code = _normalizeCode(value);
  return code == null ? null : JoinPayload(code: code);
}

String? _normalizeCode(String? raw) {
  final value = raw?.trim().toUpperCase() ?? '';
  if (value.length != AppConstants.accessCodeLength) return null;
  if (!_accessCodePattern.hasMatch(value)) return null;
  return value;
}

JoinPayload? _parseJson(String value) {
  final Object? decoded;
  try {
    decoded = jsonDecode(value);
  } on FormatException {
    return null;
  }
  if (decoded is! Map<String, dynamic>) return null;
  if (decoded['v'] != joinPayloadVersion) return null;

  final rawCode = decoded['code'];
  final code = _normalizeCode(rawCode is String ? rawCode : null);
  if (code == null) return null;

  final rawUrl = decoded['server_url'];
  final serverUrl = rawUrl is String ? normalizeServerUrl(rawUrl) : null;
  return JoinPayload(code: code, serverUrl: serverUrl);
}
