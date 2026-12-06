import 'package:flutter/material.dart';
import '../services/api_client.dart';
import '../theme/paysence_theme.dart';

class AlertsScreen extends StatelessWidget {
  final PaysenceApiClient api;
  final List<Map<String, dynamic>> alerts;
  final Future<void> Function() onUpdated;

  const AlertsScreen({
    super.key,
    required this.api,
    required this.alerts,
    required this.onUpdated,
  });

  @override
  Widget build(BuildContext context) {
    if (alerts.isEmpty) {
      return const Center(
        child: Padding(
          padding: EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(Icons.verified_user_outlined, size: 48, color: PaysenceTheme.emerald),
              SizedBox(height: 12),
              Text('No suspicious alerts', style: TextStyle(fontSize: 17, fontWeight: FontWeight.w700)),
              SizedBox(height: 4),
              Text(
                'Paysence checks for duplicates, unusually large transfers, and late-night activity.',
                textAlign: TextAlign.center,
                style: TextStyle(color: PaysenceTheme.muted, fontSize: 13),
              ),
            ],
          ),
        ),
      );
    }

    return ListView.separated(
      padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
      itemCount: alerts.length,
      separatorBuilder: (_, _) => const SizedBox(height: 10),
      itemBuilder: (ctx, i) {
        final a = alerts[i];
        final isOpen = a['status'] == 'open';
        final amt = (a['tx_amount'] as num?)?.toDouble() ?? 0.0;

        return Card(
          color: isOpen ? Colors.white : PaysenceTheme.sand,
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                      decoration: BoxDecoration(
                        color: isOpen ? PaysenceTheme.dangerSoft : PaysenceTheme.emerald.withValues(alpha: 0.1),
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: Text(
                        isOpen ? 'OPEN · ${a['type']}' : 'RESOLVED',
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w700,
                          color: isOpen ? PaysenceTheme.danger : PaysenceTheme.emerald,
                        ),
                      ),
                    ),
                    Text(
                      '\$${amt.toStringAsFixed(2)}',
                      style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w800),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                Text(
                  (a['message'] as String?) ?? '',
                  style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600, color: PaysenceTheme.ink),
                ),
                const SizedBox(height: 6),
                Text(
                  '${a['tx_description'] ?? ''} · ${(a['tx_ts'] ?? '').toString().replaceFirst('T', ' ')}',
                  style: const TextStyle(fontSize: 12, color: PaysenceTheme.muted),
                ),
                if (isOpen) ...[
                  const SizedBox(height: 12),
                  Align(
                    alignment: Alignment.centerRight,
                    child: OutlinedButton.icon(
                      onPressed: () async {
                        await api.resolveAlert(a['id'] as int);
                        await onUpdated();
                      },
                      icon: const Icon(Icons.check_rounded, size: 16),
                      label: const Text('Mark Resolved'),
                    ),
                  ),
                ],
              ],
            ),
          ),
        );
      },
    );
  }
}
