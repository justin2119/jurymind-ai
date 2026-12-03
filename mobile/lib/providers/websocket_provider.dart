import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/constants.dart';
import '../core/server_config.dart';
import '../core/ws_client.dart';
import '../models/timer.dart';
import '../models/ws_message.dart';

class LiveState {
  const LiveState({
    this.connected = false,
    this.activeCandidateId,
    this.transcript = '',
    this.insight,
    this.timer,
    this.lastEvent,
  });

  final bool connected;
  final int? activeCandidateId;
  final String transcript;
  final Map<String, dynamic>? insight;
  final TimerSnapshot? timer;
  final WsMessage? lastEvent;

  LiveState copyWith({
    bool? connected,
    int? activeCandidateId,
    String? transcript,
    Map<String, dynamic>? insight,
    TimerSnapshot? timer,
    WsMessage? lastEvent,
    bool clearInsight = false,
  }) =>
      LiveState(
        connected: connected ?? this.connected,
        activeCandidateId: activeCandidateId ?? this.activeCandidateId,
        transcript: transcript ?? this.transcript,
        insight: clearInsight ? null : (insight ?? this.insight),
        timer: timer ?? this.timer,
        lastEvent: lastEvent ?? this.lastEvent,
      );
}

/// Connects to /ws/session/{id} on the configured server and reduces incoming events into LiveState.
class LiveSessionNotifier extends StateNotifier<LiveState> {
  LiveSessionNotifier(int sessionId, String baseUrl) : super(const LiveState()) {
    _socket = SessionSocket(url: ApiConstants.wsUrlForSession(sessionId, baseUrl: baseUrl));
    _messageSub = _socket.messages.listen(_onMessage);
    _connectedSub = _socket.connected.listen((connected) {
      state = state.copyWith(connected: connected);
    });
    _socket.connect();
  }

  late final SessionSocket _socket;
  late final StreamSubscription<WsMessage> _messageSub;
  late final StreamSubscription<bool> _connectedSub;

  void _onMessage(WsMessage message) {
    switch (message.type) {
      case 'CANDIDATE_ACTIVE':
        state = state.copyWith(
          activeCandidateId: message.payload['candidate_id'] as int?,
          transcript: '',
          clearInsight: true,
          lastEvent: message,
        );
        break;
      case 'TRANSCRIPTION_CHUNK':
        final text = message.payload['text'] as String? ?? '';
        state = state.copyWith(
          transcript: '${state.transcript} $text'.trim(),
          lastEvent: message,
        );
        break;
      case 'AI_INSIGHT':
        state = state.copyWith(insight: message.payload, lastEvent: message);
        break;
      case 'TIMER_START':
      case 'TIMER_PAUSE':
      case 'TIMER_RESET':
      case 'TIMER_TICK':
        // The payload is the full server-side timer snapshot, so replace the local copy.
        state = state.copyWith(
          timer: TimerSnapshot.fromJson(message.payload, DateTime.now()),
          lastEvent: message,
        );
        break;
      default:
        state = state.copyWith(lastEvent: message);
    }
  }

  @override
  void dispose() {
    _messageSub.cancel();
    _connectedSub.cancel();
    _socket.dispose();
    super.dispose();
  }
}

/// Rebuilt when the server address changes, which closes the old socket and opens one to the new address.
final liveSessionProvider = StateNotifierProvider.family<LiveSessionNotifier, LiveState, int>(
  (ref, sessionId) {
    final baseUrl = ref.watch(serverUrlProvider);
    return LiveSessionNotifier(sessionId, baseUrl);
  },
);
