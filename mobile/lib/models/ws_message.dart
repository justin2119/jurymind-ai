class WsMessage {
  const WsMessage({
    required this.type,
    required this.sessionId,
    required this.payload,
    required this.sentAt,
  });

  final String type;
  final int sessionId;
  final Map<String, dynamic> payload;
  final DateTime? sentAt;

  factory WsMessage.fromJson(Map<String, dynamic> json) => WsMessage(
        type: json['type'] as String? ?? '',
        sessionId: json['session_id'] as int? ?? 0,
        payload: (json['payload'] as Map<String, dynamic>?) ?? const {},
        sentAt: DateTime.tryParse(json['sent_at'] as String? ?? ''),
      );
}
