class Evaluation {
  const Evaluation({
    required this.id,
    required this.candidateId,
    required this.juryName,
    required this.scores,
    required this.totalScore,
    required this.feedback,
    required this.submittedAt,
  });

  final int id;
  final int candidateId;
  final String juryName;
  final Map<int, double> scores;
  final double totalScore;
  final String? feedback;
  final DateTime submittedAt;

  factory Evaluation.fromJson(Map<String, dynamic> json) {
    final rawScores = (json['scores'] as Map<String, dynamic>? ?? {});
    return Evaluation(
      id: json['id'] as int,
      candidateId: json['candidate_id'] as int,
      juryName: json['jury_name'] as String,
      scores: rawScores.map((key, value) => MapEntry(int.parse(key), (value as num).toDouble())),
      totalScore: (json['total_score'] as num).toDouble(),
      feedback: json['feedback'] as String?,
      submittedAt: DateTime.parse(json['submitted_at'] as String),
    );
  }
}

/// An evaluation the jury member has composed and not yet confirmed by the server.
class PendingEvaluation {
  const PendingEvaluation({
    required this.candidateId,
    required this.juryName,
    required this.scores,
    required this.feedback,
  });

  final int candidateId;
  final String juryName;
  final Map<int, double> scores;
  final String? feedback;

  Map<String, dynamic> toJson() => {
        'candidate_id': candidateId,
        'jury_name': juryName,
        'scores': scores.map((key, value) => MapEntry(key.toString(), value)),
        'feedback': feedback,
      };
}
