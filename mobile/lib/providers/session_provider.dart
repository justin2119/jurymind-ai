import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/network.dart';
import '../models/candidate.dart';
import '../models/criteria.dart';
import '../models/session.dart';

final apiClientProvider = Provider<ApiClient>((ref) => ApiClient());

/// The jury member's current session context. Null means not joined yet.
class JuryContext {
  const JuryContext({required this.session, required this.juryName});

  final CompetitionSession session;
  final String juryName;
}

class JuryContextNotifier extends StateNotifier<JuryContext?> {
  JuryContextNotifier() : super(null);

  void join(CompetitionSession session, String juryName) {
    state = JuryContext(session: session, juryName: juryName);
  }

  void leave() => state = null;
}

final juryContextProvider = StateNotifierProvider<JuryContextNotifier, JuryContext?>(
  (ref) => JuryContextNotifier(),
);

/// Finds a session by access code. The backend has no code lookup, so this scans GET /api/sessions.
final sessionLookupProvider = Provider<Future<CompetitionSession> Function(String code)>((ref) {
  final api = ref.read(apiClientProvider);
  return (String code) async {
    final sessions = await api.request<List<CompetitionSession>>(
      'GET',
      '/api/sessions',
      decode: (json) => (json as List)
          .map((item) => CompetitionSession.fromJson(item as Map<String, dynamic>))
          .toList(),
    );
    final normalized = code.trim().toUpperCase();
    for (final session in sessions) {
      if (session.accessCode.toUpperCase() == normalized) return session;
    }
    throw ApiException('No session matches that access code.', statusCode: 404);
  };
});

final criteriaProvider = FutureProvider.family<List<Criteria>, int>((ref, sessionId) {
  final api = ref.read(apiClientProvider);
  return api.request<List<Criteria>>(
    'GET',
    '/api/sessions/$sessionId/criteria',
    decode: (json) => (json as List)
        .map((item) => Criteria.fromJson(item as Map<String, dynamic>))
        .toList(),
  );
});

final candidatesProvider = FutureProvider.family<List<Candidate>, int>((ref, sessionId) {
  final api = ref.read(apiClientProvider);
  return api.request<List<Candidate>>(
    'GET',
    '/api/candidates?session_id=$sessionId',
    decode: (json) => (json as List)
        .map((item) => Candidate.fromJson(item as Map<String, dynamic>))
        .toList(),
  );
});
