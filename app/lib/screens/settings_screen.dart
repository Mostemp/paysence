import 'package:flutter/material.dart';
import '../services/api_client.dart';
import '../theme/paysence_theme.dart';

class SettingsScreen extends StatefulWidget {
  final PaysenceApiClient api;
  final Future<void> Function() onReloadSample;
  final VoidCallback onSignOut;

  const SettingsScreen({
    super.key,
    required this.api,
    required this.onReloadSample,
    required this.onSignOut,
  });

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  late final TextEditingController _urlCtrl;
  String? _statusMsg;

  @override
  void initState() {
    super.initState();
    _urlCtrl = TextEditingController(text: widget.api.baseUrl);
  }

  Future<void> _testConnection() async {
    widget.api.baseUrl = _urlCtrl.text.trim();
    try {
      final ok = await widget.api.checkHealth();
      setState(() => _statusMsg = ok ? 'Connected to Flask API!' : 'Unexpected response');
    } catch (e) {
      setState(() => _statusMsg = 'Connection failed: $e');
    }
  }

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(18),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Backend Server URL', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
                const SizedBox(height: 10),
                TextField(
                  controller: _urlCtrl,
                  decoration: const InputDecoration(hintText: 'http://127.0.0.1:5000'),
                ),
                const SizedBox(height: 10),
                Wrap(
                  spacing: 8,
                  children: [
                    ActionChip(
                      label: const Text('USB (127.0.0.1:5000)'),
                      onPressed: () => setState(() => _urlCtrl.text = 'http://127.0.0.1:5000'),
                    ),
                    ActionChip(
                      label: const Text('Emulator (10.0.2.2:5000)'),
                      onPressed: () => setState(() => _urlCtrl.text = 'http://10.0.2.2:5000'),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                ElevatedButton(onPressed: _testConnection, child: const Text('Save & Test Connection')),
                if (_statusMsg != null) ...[
                  const SizedBox(height: 10),
                  Text(_statusMsg!, style: const TextStyle(fontSize: 12, color: PaysenceTheme.emerald, fontWeight: FontWeight.w600)),
                ],
              ],
            ),
          ),
        ),
        const SizedBox(height: 14),
        Card(
          child: Column(
            children: [
              ListTile(
                leading: const Icon(Icons.dataset_outlined, color: PaysenceTheme.emerald),
                title: const Text('Reload 90-Day Sample Trader Data'),
                subtitle: const Text('Resets & imports synthetic tuckshop history'),
                onTap: () async {
                  await widget.onReloadSample();
                  if (context.mounted) {
                    ScaffoldMessenger.of(context).showSnackBar(
                      const SnackBar(content: Text('90-day sample data reloaded!')),
                    );
                  }
                },
              ),
              const Divider(height: 1),
              ListTile(
                leading: const Icon(Icons.logout_rounded, color: PaysenceTheme.danger),
                title: const Text('Sign Out', style: TextStyle(color: PaysenceTheme.danger)),
                onTap: widget.onSignOut,
              ),
            ],
          ),
        ),
      ],
    );
  }
}
