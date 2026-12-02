class Candidate {
  const Candidate({
    required this.id,
    required this.sessionId,
    required this.name,
    required this.projectName,
    required this.pitchOrder,
    required this.status,
  });

  final int id;
  final int sessionId;
  final String name;
  final String projectName;
  final int pitchOrder;
  final String status;

  factory Candidate.fromJson(Map<String, dynamic> json) => Candidate(
        id: json['id'] as int,
        sessionId: json['session_id'] as int,
        name: json['name'] as String,
        projectName: json['project_name'] as String,
        pitchOrder: json['pitch_order'] as int,
        status: json['status'] as String,
      );
}
