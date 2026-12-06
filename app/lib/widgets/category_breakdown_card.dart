import 'package:flutter/material.dart';
import '../theme/paysence_theme.dart';

class CategoryBreakdownCard extends StatelessWidget {
  final List<Map<String, dynamic>> transactions;

  const CategoryBreakdownCard({super.key, required this.transactions});

  static const Map<String, Color> _categoryColors = {
    'stock purchase': Color(0xFF0A3628),
    'rent': Color(0xFF146B4F),
    'school fees': Color(0xFF22A073),
    'utilities': Color(0xFFF59E0B),
    'transport': Color(0xFF3B82F6),
    'airtime': Color(0xFF8B5CF6),
    'personal': Color(0xFFEC4899),
  };

  @override
  Widget build(BuildContext context) {
    final Map<String, double> spending = {};
    double totalOut = 0;
    double totalIn = 0;

    for (final tx in transactions) {
      final amt = (tx['amount'] as num).toDouble();
      if (tx['direction'] == 'out') {
        final cat = (tx['category'] as String?) ?? 'personal';
        spending[cat] = (spending[cat] ?? 0) + amt;
        totalOut += amt;
      } else {
        totalIn += amt;
      }
    }

    final sorted = spending.entries.toList()..sort((a, b) => b.value.compareTo(a.value));
    final top = sorted.take(5).toList();

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                const Text(
                  'Spending by Category',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700, color: PaysenceTheme.ink),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                  decoration: BoxDecoration(
                    color: PaysenceTheme.emerald.withValues(alpha: 0.1),
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Text(
                    'Sales In: \$${totalIn.toStringAsFixed(0)}',
                    style: const TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.w700,
                      color: PaysenceTheme.emerald,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 14),
            if (top.isEmpty)
              const Text('No outgoing expenses yet.', style: TextStyle(color: PaysenceTheme.muted))
            else
              ...top.map((entry) {
                final pct = totalOut > 0 ? (entry.value / totalOut) : 0.0;
                final color = _categoryColors[entry.key] ?? PaysenceTheme.muted;
                return Padding(
                  padding: const EdgeInsets.only(bottom: 12),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Row(
                            children: [
                              Container(
                                width: 10,
                                height: 10,
                                decoration: BoxDecoration(color: color, shape: BoxShape.circle),
                              ),
                              const SizedBox(width: 8),
                              Text(
                                _titleCase(entry.key),
                                style: const TextStyle(
                                  fontSize: 13,
                                  fontWeight: FontWeight.w600,
                                  color: PaysenceTheme.ink,
                                ),
                              ),
                            ],
                          ),
                          Text(
                            '\$${entry.value.toStringAsFixed(2)} (${(pct * 100).toStringAsFixed(0)}%)',
                            style: const TextStyle(
                              fontSize: 13,
                              fontWeight: FontWeight.w600,
                              color: PaysenceTheme.muted,
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 6),
                      ClipRRect(
                        borderRadius: BorderRadius.circular(6),
                        child: LinearProgressIndicator(
                          value: pct.clamp(0.0, 1.0),
                          minHeight: 7,
                          backgroundColor: PaysenceTheme.sand,
                          valueColor: AlwaysStoppedAnimation<Color>(color),
                        ),
                      ),
                    ],
                  ),
                );
              }),
          ],
        ),
      ),
    );
  }

  String _titleCase(String s) => s
      .split(' ')
      .map((w) => w.isEmpty ? w : '${w[0].toUpperCase()}${w.substring(1)}')
      .join(' ');
}
