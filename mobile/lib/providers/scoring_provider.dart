import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/network.dart';
import '../models/criteria.dart';
import '../models/evaluation.dart';
import 'session_provider.dart';

/// Draft scores for one candidate, keyed by criteria id.
class ScoreDraft {
  const ScoreDraft({this.scores = const {}, this.feedback = ''});

  final Map<int, double> scores;
  final String feedback;

  /// Weighted percentage from 0 to 100, matching the backend formula.
  double weightedPercentage(List<Criteria> criteria) {
    final totalWeight = criteria.fold<double>(0, (sum, item) => sum + item.weight);
    if (totalWeight <= 0) return 0;
    var accumulated = 0.0;
    for (final criterion in criteria) {
      final awarded = scores[criterion.id] ?? 0;
      accumulated += criterion.weight * (awarded / criterion.maxPoints);
    }
    return accumulated / totalWeight * 100;
  }

  ScoreDraft copyWith({Map<int, double>? scores, String? feedback}) =>
      ScoreDraft(scores: scores ?? this.scores, feedback: feedback ?? this.feedback);
}

class ScoreDraftNotifier extends StateNotifier<ScoreDraft> {
  ScoreDraftNotifier() : super(const ScoreDraft());

  void setScore(int criteriaId, double value, int maxPoints) {
    final clamped = value.clamp(0, maxPoints).toDouble();
    state = state.copyWith(scores: {...state.scores, criteriaId: clamped});
  }

  void setFeedback(String text) => state = state.copyWith(feedback: text);

  /// Replaces the draft with a saved evaluation so the jury member can edit it.
  void load(Map<int, double> scores, String feedback) =>
      state = ScoreDraft(scores: scores, feedback: feedback);
}

final scoreDraftProvider =
    StateNotifierProvider.autoDispose.family<ScoreDraftNotifier, ScoreDraft, int>(
  (ref, candidateId) => ScoreDraftNotifier(),
);

/// The current jury member's saved evaluation for a candidate, or null if none exists yet.
final existingEvaluationProvider =
    FutureProvider.autoDispose.family<Evaluation?, int>((ref, candidateId) async {
  final jury = ref.watch(juryContextProvider);
  if (jury == null) return null;
  final api = ref.read(apiClientProvider);
  try {
    return await api.request<Evaluation>(
      'GET',
      '/api/evaluations/candidate/$candidateId/jury/${Uri.encodeComponent(jury.juryName)}',
      decode: (json) => Evaluation.fromJson(json as Map<String, dynamic>),
    );
  } on ApiException catch (error) {
    if (error.statusCode == 404) return null;
    rethrow;
  }
});

/// Evaluations that failed because of a network error. Retried on demand.
class OutboxNotifier extends StateNotifier<List<PendingEvaluation>> {
  OutboxNotifier(this._api) : super(const []);

  final ApiClient _api;

  void enqueue(PendingEvaluation item) => state = [...state, item];

  /// Tries each queued evaluation once. Returns how many were delivered.
  Future<int> flush() async {
    var delivered = 0;
    final remaining = <PendingEvaluation>[];
    for (final item in state) {
      try {
        await _api.request<Map<String, dynamic>>(
          'POST',
          '/api/evaluations',
          body: item.toJson(),
          decode: (json) => json as Map<String, dynamic>,
        );
        delivered++;
      } on ApiException catch (error) {
        if (error.isNetwork) remaining.add(item);
        // Server rejections are dropped so one bad entry cannot block the queue.
      }
    }
    state = remaining;
    return delivered;
  }
}

final outboxProvider = StateNotifierProvider<OutboxNotifier, List<PendingEvaluation>>(
  (ref) => OutboxNotifier(ref.read(apiClientProvider)),
);
