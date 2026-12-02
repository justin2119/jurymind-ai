import 'dart:async';
import 'dart:convert';

import 'package:web_socket_channel/web_socket_channel.dart';

import '../models/ws_message.dart';

/// Owns one WebSocket connection to a session and reconnects with exponential backoff.
class SessionSocket {
  SessionSocket({required this.url, this.maxBackoffSeconds = 16});

  final String url;
  final int maxBackoffSeconds;

  final _controller = StreamController<WsMessage>.broadcast();
  final _statusController = StreamController<bool>.broadcast();
  WebSocketChannel? _channel;
  StreamSubscription<dynamic>? _subscription;
  Timer? _retryTimer;
  int _attempt = 0;
  bool _closed = false;

  Stream<WsMessage> get messages => _controller.stream;
  Stream<bool> get connected => _statusController.stream;

  void connect() {
    if (_closed) return;
    final channel = WebSocketChannel.connect(Uri.parse(url));
    _channel = channel;
    _subscription = channel.stream.listen(
      (raw) {
        _attempt = 0;
        _statusController.add(true);
        if (raw is! String) return;
        try {
          final decoded = jsonDecode(raw);
          if (decoded is Map<String, dynamic>) {
            _controller.add(WsMessage.fromJson(decoded));
          }
        } catch (_) {
          // ignore malformed frames
        }
      },
      onError: (_) => _scheduleReconnect(),
      onDone: _scheduleReconnect,
    );
  }

  void _scheduleReconnect() {
    if (_closed) return;
    _statusController.add(false);
    _subscription?.cancel();
    _channel = null;
    final seconds = (1 << _attempt).clamp(1, maxBackoffSeconds);
    _attempt++;
    _retryTimer?.cancel();
    _retryTimer = Timer(Duration(seconds: seconds), connect);
  }

  Future<void> dispose() async {
    _closed = true;
    _retryTimer?.cancel();
    await _subscription?.cancel();
    await _channel?.sink.close();
    await _controller.close();
    await _statusController.close();
  }
}
