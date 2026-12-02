/// Server-authoritative pitch timer state, received over the session WebSocket.
class TimerSnapshot {
  const TimerSnapshot({
    required this.candidateId,
    required this.durationSeconds,
    required this.remainingSeconds,
    required this.isRunning,
    required this.expired,
    required this.receivedAt,
  });

  final int? candidateId;
  final int durationSeconds;
  final double remainingSeconds;
  final bool isRunning;
  final bool expired;

  /// Local time the snapshot arrived. Used to count down smoothly while running.
  final DateTime receivedAt;

  factory TimerSnapshot.fromJson(Map<String, dynamic> json, DateTime receivedAt) => TimerSnapshot(
        candidateId: json['candidate_id'] as int?,
        durationSeconds: json['duration_seconds'] as int? ?? 300,
        remainingSeconds: (json['remaining_seconds'] as num? ?? 0).toDouble(),
        isRunning: json['is_running'] as bool? ?? false,
        expired: json['expired'] as bool? ?? false,
        receivedAt: receivedAt,
      );
}
