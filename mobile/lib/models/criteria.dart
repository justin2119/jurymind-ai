class Criteria {
  const Criteria({
    required this.id,
    required this.sessionId,
    required this.name,
    required this.description,
    required this.maxPoints,
    required this.weight,
  });

  final int id;
  final int sessionId;
  final String name;
  final String? description;
  final int maxPoints;
  final double weight;

  factory Criteria.fromJson(Map<String, dynamic> json) => Criteria(
        id: json['id'] as int,
        sessionId: json['session_id'] as int,
        name: json['name'] as String,
        description: json['description'] as String?,
        maxPoints: json['max_points'] as int,
        weight: (json['weight'] as num).toDouble(),
      );
}
