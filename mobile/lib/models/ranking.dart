/// Deterministic ranking (Option B), ported from PitchMind.
///
/// Ordering: weighted score DESC, then team/candidate name ASC (case-insensitive),
/// then candidate id ASC. Only aggregated scores are used: individual jury
/// names are never part of this model, so the ranking stays anonymous.

/// Message shown when no evaluation has been submitted yet.
const String noEvaluationsMessage = 'Aucune évaluation soumise pour le moment';

/// One candidate's aggregated result, without any jury identity.
class RankingEntry {
  const RankingEntry({
    required this.candidateId,
    required this.candidateName,
    required this.projectName,
    required this.weightedScore,
    required this.juryCount,
  });

  final int candidateId;
  final String candidateName;
  final String projectName;
  final double weightedScore;
  final int juryCount;
}

/// Returns entries sorted deterministically. Does not mutate [entries].
List<RankingEntry> rankEntries(Iterable<RankingEntry> entries) {
  final sorted = List<RankingEntry>.of(entries);
  sorted.sort((a, b) {
    // Round to 2 decimals so floating-point noise cannot reorder ties.
    final scoreA = double.parse(a.weightedScore.toStringAsFixed(2));
    final scoreB = double.parse(b.weightedScore.toStringAsFixed(2));
    if (scoreA != scoreB) return scoreB.compareTo(scoreA);
    final nameCompare = a.candidateName.toLowerCase().compareTo(b.candidateName.toLowerCase());
    if (nameCompare != 0) return nameCompare;
    return a.candidateId.compareTo(b.candidateId);
  });
  return sorted;
}

/// Empty-state text for a ranking with no submitted evaluations, or null if there is a ranking.
String? rankingEmptyState(Iterable<RankingEntry> entries) {
  final hasEvaluations = entries.any((entry) => entry.juryCount > 0);
  return hasEvaluations ? null : noEvaluationsMessage;
}
