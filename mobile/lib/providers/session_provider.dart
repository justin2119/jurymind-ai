import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/network.dart';
import '../core/server_config.dart';
import '../models/candidate.dart';
import '../models/criteria.dart';
import '../models/session.dart';

/// Rebuilt whenever the server address changes, so every request uses the new address.
final apiClientProvider = Provider<ApiClient>((ref) {
  final baseUrl = ref.watch(serverUrlProvider);
  return ApiClient(baseUrl: baseUrl);
});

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

/// Resolves an access code with GET /api/sessions/join/{access_code}. Throws ApiException(404) when no session matches.
/// Watches the API client so a server address change (for example from a scanned QR code) takes effect.
final sessionLookupProvider = Provider<Future<CompetitionSession> Function(String code)>((ref) {
  final api = ref.watch(apiClientProvider);
  return (String code) => api.request<CompetitionSession>(
        'GET',
        '/api/sessions/join/${Uri.encodeComponent(code.trim().toUpperCase())}',
        decode: (json) => CompetitionSession.fromJson(
          (json as Map<String, dynamic>)['session'] as Map<String, dynamic>,
        ),
      );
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
