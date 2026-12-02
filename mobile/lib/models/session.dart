class CompetitionSession {
  const CompetitionSession({
    required this.id,
    required this.title,
    required this.accessCode,
    required this.status,
  });

  final int id;
  final String title;
  final String accessCode;
  final String status;

  factory CompetitionSession.fromJson(Map<String, dynamic> json) => CompetitionSession(
        id: json['id'] as int,
        title: json['title'] as String,
        accessCode: json['access_code'] as String,
        status: json['status'] as String,
      );
}
