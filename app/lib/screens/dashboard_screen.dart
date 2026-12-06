import 'package:flutter/material.dart';
import '../services/api_client.dart';
import '../theme/paysence_theme.dart';
import '../widgets/category_breakdown_card.dart';
import '../widgets/forecast_chart.dart';

class DashboardScreen extends StatelessWidget {
  final PaysenceApiClient api;
  final Map<String, dynamic>? forecast;
  final Map<String, dynamic>? advice;
  final List<Map<String, dynamic>> transactions;
  final List<Map<String, dynamic>> openAlerts;
  final bool loading;
  final Future<void> Function() onRefresh;
  final VoidCallback onOpenAlerts;
  final Future<void> Function() onLoadSample;

  const DashboardScreen({
    super.key,
    required this.api,
    required this.forecast,
    required this.advice,
    required this.transactions,
    required this.openAlerts,
    required this.loading,
    required this.onRefresh,
    required this.onOpenAlerts,
    required this.onLoadSample,
  });

  @override
  Widget build(BuildContext context) {
    final currentBalance = (forecast?['current_balance'] as num?)?.toDouble() ?? 0.0;
    final safetyThreshold = (forecast?['safety_threshold'] as num?)?.toDouble() ?? 50.0;
    final lowBalanceDate = forecast?['low_balance_date'] as String?;
    final modelUsed = (forecast?['model_used'] as String?) ?? 'seasonal_naive';
    final backtestMae = (forecast?['backtest_mae'] as num?)?.toDouble() ?? 0.0;
    final lowHistory = (forecast?['low_history_warning'] as bool?) ?? false;
    final days = List<Map<String, dynamic>>.from((forecast?['days'] as List?) ?? const []);

    final net7d = _compute7DayNet(transactions);

    return RefreshIndicator(
      onRefresh: onRefresh,
      color: PaysenceTheme.emerald,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 28),
        children: [
          // Top greeting row
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Hello, ${api.userName}',
                    style: const TextStyle(
                      fontSize: 22,
                      fontWeight: FontWeight.w800,
                      color: PaysenceTheme.ink,
                      letterSpacing: -0.4,
                    ),
                  ),
                  const Text(
                    'Your mobile money cashflow pulse',
                    style: TextStyle(fontSize: 13, color: PaysenceTheme.muted),
                  ),
                ],
              ),
              IconButton.filledTonal(
                onPressed: loading ? null : onRefresh,
                style: IconButton.styleFrom(backgroundColor: Colors.white),
                icon: loading
                    ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                    : const Icon(Icons.refresh_rounded, color: PaysenceTheme.forest),
              ),
            ],
          ),
          const SizedBox(height: 16),

          // Balance Hero Card
          Container(
            padding: const EdgeInsets.all(22),
            decoration: BoxDecoration(
              gradient: const LinearGradient(
                colors: [PaysenceTheme.forest, PaysenceTheme.emerald],
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
              ),
              borderRadius: BorderRadius.circular(24),
              boxShadow: [
                BoxShadow(
                  color: PaysenceTheme.forest.withValues(alpha: 0.22),
                  blurRadius: 18,
                  offset: const Offset(0, 8),
                ),
              ],
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    const Text(
                      'CURRENT BALANCE',
                      style: TextStyle(
                        color: Colors.white70,
                        fontSize: 11,
                        fontWeight: FontWeight.w700,
                        letterSpacing: 1.1,
                      ),
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                      decoration: BoxDecoration(
                        color: (lowBalanceDate == null ? PaysenceTheme.mint : PaysenceTheme.gold)
                            .withValues(alpha: 0.22),
                        borderRadius: BorderRadius.circular(20),
                      ),
                      child: Text(
                        lowBalanceDate == null ? 'Healthy Buffer' : 'Low Balance Alert',
                        style: TextStyle(
                          color: lowBalanceDate == null ? const Color(0xFF9BF6D1) : PaysenceTheme.gold,
                          fontSize: 11,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                Text(
                  '\$${currentBalance.toStringAsFixed(2)}',
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 38,
                    fontWeight: FontWeight.w800,
                    letterSpacing: -1.0,
                  ),
                ),
                const SizedBox(height: 14),
                Row(
                  children: [
                    _HeroStatPill(
                      icon: net7d >= 0 ? Icons.trending_up : Icons.trending_down,
                      label: '7d Net',
                      value: '${net7d >= 0 ? '+' : ''}\$${net7d.toStringAsFixed(2)}',
                    ),
                    const SizedBox(width: 10),
                    _HeroStatPill(
                      icon: Icons.warning_amber_rounded,
                      label: 'Open Alerts',
                      value: '${openAlerts.length}',
                    ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 14),

          if (transactions.isEmpty) ...[
            Card(
              child: Padding(
                padding: const EdgeInsets.all(18),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'No transactions imported yet',
                      style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
                    ),
                    const SizedBox(height: 6),
                    const Text(
                      'Load the 90-day synthetic trader history to see your forecast, anomaly flags, and AI coaching.',
                      style: TextStyle(color: PaysenceTheme.muted, fontSize: 13),
                    ),
                    const SizedBox(height: 12),
                    ElevatedButton.icon(
                      onPressed: loading ? null : onLoadSample,
                      icon: const Icon(Icons.download_rounded),
                      label: const Text('Load 90-Day Sample Data'),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 14),
          ],

          // Low balance warning banner
          if (lowBalanceDate != null) ...[
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: PaysenceTheme.warningSoft,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: PaysenceTheme.gold.withValues(alpha: 0.5)),
              ),
              child: Row(
                children: [
                  const Icon(Icons.notifications_active_rounded, color: PaysenceTheme.gold),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Text(
                      'Projected balance dips below \$${safetyThreshold.toStringAsFixed(0)} around $lowBalanceDate. Set aside restock cash early.',
                      style: const TextStyle(color: PaysenceTheme.ink, fontSize: 13, fontWeight: FontWeight.w600),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),
          ],

          // 14-Day Forecast Chart Card
          Card(
            child: Padding(
              padding: const EdgeInsets.all(18),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Text(
                        '14-Day Cashflow Forecast',
                        style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700, color: PaysenceTheme.ink),
                      ),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
                        decoration: BoxDecoration(
                          color: PaysenceTheme.sand,
                          borderRadius: BorderRadius.circular(12),
                        ),
                        child: Text(
                          '${modelUsed.replaceAll('_', ' ')} · MAE \$${backtestMae.toStringAsFixed(1)}',
                          style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: PaysenceTheme.muted),
                        ),
                      ),
                    ],
                  ),
                  if (lowHistory) ...[
                    const SizedBox(height: 6),
                    const Text(
                      'Fewer than 30 days of history — using baseline forecast.',
                      style: TextStyle(fontSize: 12, color: PaysenceTheme.gold, fontWeight: FontWeight.w600),
                    ),
                  ],
                  const SizedBox(height: 12),
                  ForecastChart(days: days, safetyThreshold: safetyThreshold),
                  const SizedBox(height: 8),
                  const Row(
                    children: [
                      _LegendDot(color: PaysenceTheme.forest, label: 'Expected balance'),
                      SizedBox(width: 14),
                      _LegendDot(color: PaysenceTheme.gold, label: 'Safety level'),
                    ],
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 14),

          // Weekly AI Coach Card
          if (advice != null) ...[
            Card(
              child: Padding(
                padding: const EdgeInsets.all(18),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Container(
                          padding: const EdgeInsets.all(8),
                          decoration: BoxDecoration(
                            color: PaysenceTheme.emerald.withValues(alpha: 0.12),
                            borderRadius: BorderRadius.circular(12),
                          ),
                          child: const Icon(Icons.auto_awesome, color: PaysenceTheme.emerald, size: 18),
                        ),
                        const SizedBox(width: 10),
                        const Text(
                          'Weekly AI Coach',
                          style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700, color: PaysenceTheme.ink),
                        ),
                      ],
                    ),
                    const SizedBox(height: 12),
                    Text(
                      (advice!['text'] as String?) ?? '',
                      style: const TextStyle(fontSize: 14, color: PaysenceTheme.ink, height: 1.45),
                    ),
                    const SizedBox(height: 10),
                    Text(
                      (advice!['disclaimer'] as String?) ?? 'Guidance only, not financial advice.',
                      style: const TextStyle(fontSize: 11, color: PaysenceTheme.muted, fontStyle: FontStyle.italic),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 14),
          ],

          // Active Alerts Preview Card
          if (openAlerts.isNotEmpty) ...[
            Card(
              color: PaysenceTheme.dangerSoft,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(20),
                side: BorderSide(color: PaysenceTheme.danger.withValues(alpha: 0.25)),
              ),
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: PaysenceTheme.danger.withValues(alpha: 0.12),
                        shape: BoxShape.circle,
                      ),
                      child: const Icon(Icons.shield_outlined, color: PaysenceTheme.danger),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            '${openAlerts.length} Suspicious Transaction${openAlerts.length == 1 ? '' : 's'}',
                            style: const TextStyle(
                              fontSize: 14,
                              fontWeight: FontWeight.w700,
                              color: PaysenceTheme.danger,
                            ),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            (openAlerts.first['message'] as String?) ?? 'Tap to review flagged items',
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(fontSize: 12, color: PaysenceTheme.ink),
                          ),
                        ],
                      ),
                    ),
                    TextButton(
                      onPressed: onOpenAlerts,
                      child: const Text('Review', style: TextStyle(color: PaysenceTheme.danger, fontWeight: FontWeight.w700)),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 14),
          ],

          // Category Breakdown Card
          CategoryBreakdownCard(transactions: transactions),
        ],
      ),
    );
  }

  double _compute7DayNet(List<Map<String, dynamic>> txs) {
    if (txs.isEmpty) return 0.0;
    final latestDt = DateTime.tryParse(txs.first['ts'] as String? ?? '');
    if (latestDt == null) return 0.0;
    final cutoff = latestDt.subtract(const Duration(days: 7));
    double net = 0.0;
    for (final tx in txs) {
      final dt = DateTime.tryParse(tx['ts'] as String? ?? '');
      if (dt == null || dt.isBefore(cutoff)) continue;
      final amt = (tx['amount'] as num).toDouble();
      net += tx['direction'] == 'in' ? amt : -amt;
    }
    return net;
  }
}

class _HeroStatPill extends StatelessWidget {
  final IconData icon;
  final String label;
  final String value;

  const _HeroStatPill({required this.icon, required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.13),
        borderRadius: BorderRadius.circular(14),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, color: Colors.white, size: 15),
          const SizedBox(width: 6),
          Text('$label: ', style: const TextStyle(color: Colors.white70, fontSize: 12)),
          Text(value, style: const TextStyle(color: Colors.white, fontSize: 12, fontWeight: FontWeight.w700)),
        ],
      ),
    );
  }
}

class _LegendDot extends StatelessWidget {
  final Color color;
  final String label;

  const _LegendDot({required this.color, required this.label});

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Container(width: 10, height: 10, decoration: BoxDecoration(color: color, shape: BoxShape.circle)),
        const SizedBox(width: 6),
        Text(label, style: const TextStyle(fontSize: 11, color: PaysenceTheme.muted, fontWeight: FontWeight.w500)),
      ],
    );
  }
}
