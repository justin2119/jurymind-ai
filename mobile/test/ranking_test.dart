import 'package:flutter_test/flutter_test.dart';
import 'package:jurymind_mobile/models/ranking.dart';

RankingEntry entry(int id, String name, double score, {int juries = 1}) => RankingEntry(
      candidateId: id,
      candidateName: name,
      projectName: 'Projet $id',
      weightedScore: score,
      juryCount: juries,
    );

void main() {
  test('orders by score descending', () {
    final ranked = rankEntries([entry(1, 'Alpha', 60), entry(2, 'Beta', 80)]);
    expect(ranked.map((e) => e.candidateId), [2, 1]);
  });

  test('breaks score ties by name, case-insensitive ascending', () {
    final ranked = rankEntries([
      entry(1, 'zèbre', 70),
      entry(2, 'Alpha', 70),
      entry(3, 'beta', 70),
    ]);
    expect(ranked.map((e) => e.candidateName), ['Alpha', 'beta', 'zèbre']);
  });

  test('breaks name ties by candidate id ascending', () {
    final ranked = rankEntries([entry(9, 'Same', 50), entry(4, 'same', 50)]);
    expect(ranked.map((e) => e.candidateId), [4, 9]);
  });

  test('ignores floating-point noise below two decimals', () {
    final ranked = rankEntries([
      entry(1, 'Beta', 70.000000001),
      entry(2, 'Alpha', 70.0),
    ]);
    expect(ranked.map((e) => e.candidateName), ['Alpha', 'Beta']);
  });

  test('does not mutate the input list', () {
    final input = [entry(1, 'Alpha', 10), entry(2, 'Beta', 90)];
    rankEntries(input);
    expect(input.map((e) => e.candidateId), [1, 2]);
  });

  test('returns the empty-state message when no evaluation was submitted', () {
    expect(
      rankingEmptyState([entry(1, 'Alpha', 0, juries: 0)]),
      'Aucune évaluation soumise pour le moment',
    );
    expect(rankingEmptyState(const []), 'Aucune évaluation soumise pour le moment');
  });

  test('returns no empty state when at least one evaluation exists', () {
    expect(rankingEmptyState([entry(1, 'Alpha', 42)]), isNull);
  });
}
