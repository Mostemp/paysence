import 'package:flutter/material.dart';
import '../services/api_client.dart';
import '../theme/paysence_theme.dart';

class TransactionsScreen extends StatefulWidget {
  final PaysenceApiClient api;
  final List<Map<String, dynamic>> transactions;
  final Future<void> Function() onUpdated;

  const TransactionsScreen({
    super.key,
    required this.api,
    required this.transactions,
    required this.onUpdated,
  });

  @override
  State<TransactionsScreen> createState() => _TransactionsScreenState();
}

class _TransactionsScreenState extends State<TransactionsScreen> {
  String _selectedCategory = 'all';

  static const List<String> _categories = [
    'stock purchase',
    'transport',
    'airtime',
    'school fees',
    'rent',
    'utilities',
    'personal',
    'sales income',
    'other income',
  ];

  Future<void> _pickCategory(Map<String, dynamic> tx) async {
    final chosen = await showModalBottomSheet<String>(
      context: context,
      showDragHandle: true,
      builder: (ctx) => ListView(
        shrinkWrap: true,
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 20),
        children: [
          const Text(
            'Correct Category',
            style: TextStyle(fontSize: 17, fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 6),
          Text(
            tx['description'] as String? ?? '',
            style: const TextStyle(color: PaysenceTheme.muted, fontSize: 13),
          ),
          const SizedBox(height: 12),
          ..._categories.map(
            (cat) => ListTile(
              title: Text(cat),
              trailing: tx['category'] == cat
                  ? const Icon(Icons.check_circle, color: PaysenceTheme.emerald)
                  : null,
              onTap: () => Navigator.pop(ctx, cat),
            ),
          ),
        ],
      ),
    );
    if (chosen != null && chosen != tx['category']) {
      await widget.api.updateCategory(tx['id'] as int, chosen);
      await widget.onUpdated();
    }
  }

  @override
  Widget build(BuildContext context) {
    final filtered = _selectedCategory == 'all'
        ? widget.transactions
        : widget.transactions.where((t) => t['category'] == _selectedCategory).toList();

    return Column(
      children: [
        SizedBox(
          height: 48,
          child: ListView(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.symmetric(horizontal: 16),
            children: ['all', ..._categories].map((cat) {
              final selected = _selectedCategory == cat;
              return Padding(
                padding: const EdgeInsets.only(right: 8),
                child: ChoiceChip(
                  label: Text(cat),
                  selected: selected,
                  selectedColor: PaysenceTheme.emerald,
                  labelStyle: TextStyle(
                    color: selected ? Colors.white : PaysenceTheme.ink,
                    fontSize: 12,
                    fontWeight: FontWeight.w600,
                  ),
                  onSelected: (_) => setState(() => _selectedCategory = cat),
                ),
              );
            }).toList(),
          ),
        ),
        const SizedBox(height: 8),
        Expanded(
          child: filtered.isEmpty
              ? const Center(child: Text('No transactions match this filter.', style: TextStyle(color: PaysenceTheme.muted)))
              : ListView.separated(
                  padding: const EdgeInsets.fromLTRB(16, 4, 16, 24),
                  itemCount: filtered.length,
                  separatorBuilder: (_, _) => const SizedBox(height: 8),
                  itemBuilder: (ctx, i) {
                    final tx = filtered[i];
                    final isIn = tx['direction'] == 'in';
                    final flagged = tx['flagged'] == true;
                    final amt = (tx['amount'] as num).toDouble();
                    final ts = (tx['ts'] as String).replaceFirst('T', ' ').substring(0, 16);

                    return Card(
                      child: ListTile(
                        onTap: () => _pickCategory(tx),
                        leading: CircleAvatar(
                          backgroundColor: flagged
                              ? PaysenceTheme.dangerSoft
                              : (isIn ? PaysenceTheme.emerald.withValues(alpha: 0.12) : PaysenceTheme.sand),
                          child: Icon(
                            flagged
                                ? Icons.warning_amber_rounded
                                : (isIn ? Icons.south_west_rounded : Icons.north_east_rounded),
                            color: flagged ? PaysenceTheme.danger : (isIn ? PaysenceTheme.emerald : PaysenceTheme.ink),
                            size: 18,
                          ),
                        ),
                        title: Text(
                          tx['description'] as String? ?? '',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
                        ),
                        subtitle: Text(
                          '$ts · ${tx['category'] ?? 'uncategorised'} (${tx['category_source'] ?? 'rule'})',
                          style: const TextStyle(fontSize: 11, color: PaysenceTheme.muted),
                        ),
                        trailing: Text(
                          '${isIn ? '+' : '-'}\$${amt.toStringAsFixed(2)}',
                          style: TextStyle(
                            fontSize: 14,
                            fontWeight: FontWeight.w700,
                            color: isIn ? PaysenceTheme.emerald : PaysenceTheme.ink,
                          ),
                        ),
                      ),
                    );
                  },
                ),
        ),
      ],
    );
  }
}
