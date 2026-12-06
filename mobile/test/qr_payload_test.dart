import 'package:flutter_test/flutter_test.dart';
import 'package:jurymind_mobile/core/qr_payload.dart';

void main() {
  group('parseJoinPayload', () {
    test('parses the JSON payload with code and server url', () {
      final payload = parseJoinPayload('{"v":1,"code":"abc123","server_url":"http://192.168.1.10:8000"}');
      expect(payload, isNotNull);
      expect(payload!.code, 'ABC123');
      expect(payload.serverUrl, 'http://192.168.1.10:8000');
    });

    test('accepts a raw access code with no server url', () {
      final payload = parseJoinPayload('ab12cd');
      expect(payload, isNotNull);
      expect(payload!.code, 'AB12CD');
      expect(payload.serverUrl, isNull);
    });

    test('trims surrounding whitespace', () {
      final payload = parseJoinPayload('  ab12cd \n');
      expect(payload?.code, 'AB12CD');
    });

    test('rejects an unsupported version', () {
      expect(parseJoinPayload('{"v":2,"code":"AB12CD"}'), isNull);
    });

    test('rejects malformed JSON', () {
      expect(parseJoinPayload('{bad json'), isNull);
    });

    test('rejects a code with the wrong length', () {
      expect(parseJoinPayload('12345'), isNull);
      expect(parseJoinPayload('{"v":1,"code":"1234567"}'), isNull);
    });

    test('rejects a code with invalid characters', () {
      expect(parseJoinPayload('AB-12C'), isNull);
    });

    test('keeps the code but drops an invalid server url', () {
      final payload = parseJoinPayload('{"v":1,"code":"AB12CD","server_url":"ftp://nope"}');
      expect(payload, isNotNull);
      expect(payload!.code, 'AB12CD');
      expect(payload.serverUrl, isNull);
    });

    test('returns null for empty input', () {
      expect(parseJoinPayload('   '), isNull);
    });
  });
}
