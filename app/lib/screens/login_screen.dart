import 'package:flutter/material.dart';
import '../services/api_client.dart';
import '../theme/paysence_theme.dart';

class LoginScreen extends StatefulWidget {
  final PaysenceApiClient api;
  final VoidCallback onAuthenticated;

  const LoginScreen({
    super.key,
    required this.api,
    required this.onAuthenticated,
  });

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _nameCtrl = TextEditingController(text: 'Tendai Moyo');
  final _phoneCtrl = TextEditingController(text: '0772123456');
  final _passCtrl = TextEditingController(text: 'paysence123');
  bool _isRegister = false;
  bool _loading = false;
  String? _error;

  Future<void> _submit() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      if (_isRegister) {
        await widget.api.register(
          name: _nameCtrl.text.trim(),
          phone: _phoneCtrl.text.trim(),
          password: _passCtrl.text,
        );
      } else {
        await widget.api.login(
          phone: _phoneCtrl.text.trim(),
          password: _passCtrl.text,
        );
      }
      if (mounted) widget.onAuthenticated();
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _quickDemo() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    const demoPhone = '0772000999';
    const demoPass = 'demo1234';
    try {
      try {
        await widget.api.login(phone: demoPhone, password: demoPass);
      } on ApiException {
        await widget.api.register(
          name: 'Tendai Tuckshop',
          phone: demoPhone,
          password: demoPass,
        );
      }
      await widget.api.importSampleData();
      if (mounted) widget.onAuthenticated();
    } catch (e) {
      setState(() => _error = 'Could not reach API at ${widget.api.baseUrl}: $e');
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _editServerUrl() async {
    final ctrl = TextEditingController(text: widget.api.baseUrl);
    final updated = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Backend API URL'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            TextField(
              controller: ctrl,
              decoration: const InputDecoration(hintText: 'http://127.0.0.1:5000'),
            ),
            const SizedBox(height: 10),
            Wrap(
              spacing: 8,
              children: [
                ActionChip(
                  label: const Text('USB (127.0.0.1)'),
                  onPressed: () => ctrl.text = 'http://127.0.0.1:5000',
                ),
                ActionChip(
                  label: const Text('Emulator (10.0.2.2)'),
                  onPressed: () => ctrl.text = 'http://10.0.2.2:5000',
                ),
              ],
            ),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
          ElevatedButton(onPressed: () => Navigator.pop(ctx, ctrl.text.trim()), child: const Text('Save')),
        ],
      ),
    );
    if (updated != null && updated.isNotEmpty) {
      setState(() => widget.api.baseUrl = updated);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const SizedBox(height: 18),
              Container(
                padding: const EdgeInsets.all(22),
                decoration: BoxDecoration(
                  gradient: const LinearGradient(
                    colors: [PaysenceTheme.forest, PaysenceTheme.emerald],
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                  ),
                  borderRadius: BorderRadius.circular(24),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                          decoration: BoxDecoration(
                            color: PaysenceTheme.gold.withValues(alpha: 0.2),
                            borderRadius: BorderRadius.circular(20),
                          ),
                          child: const Text(
                            'AI Cashflow Coach',
                            style: TextStyle(
                              color: PaysenceTheme.gold,
                              fontWeight: FontWeight.w700,
                              fontSize: 12,
                            ),
                          ),
                        ),
                        IconButton(
                          icon: const Icon(Icons.dns_outlined, color: Colors.white70),
                          tooltip: 'Server URL',
                          onPressed: _editServerUrl,
                        ),
                      ],
                    ),
                    const SizedBox(height: 14),
                    const Text(
                      'Paysence',
                      style: TextStyle(
                        color: Colors.white,
                        fontSize: 32,
                        fontWeight: FontWeight.w800,
                        letterSpacing: -0.8,
                      ),
                    ),
                    const SizedBox(height: 6),
                    const Text(
                      'Forecast your 14-day mobile money balance, spot suspicious payments, and know when to restock.',
                      style: TextStyle(color: Colors.white70, fontSize: 14, height: 1.4),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 24),
              ElevatedButton.icon(
                onPressed: _loading ? null : _quickDemo,
                style: ElevatedButton.styleFrom(
                  backgroundColor: PaysenceTheme.gold,
                  foregroundColor: PaysenceTheme.forest,
                ),
                icon: const Icon(Icons.bolt_rounded),
                label: const Text('One-Tap Demo Trader (90-Day Data)'),
              ),
              const SizedBox(height: 22),
              Row(
                children: [
                  const Expanded(child: Divider(color: PaysenceTheme.cardBorder)),
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 12),
                    child: Text(
                      _isRegister ? 'Create Trader Account' : 'Or Sign In',
                      style: const TextStyle(color: PaysenceTheme.muted, fontSize: 12, fontWeight: FontWeight.w600),
                    ),
                  ),
                  const Expanded(child: Divider(color: PaysenceTheme.cardBorder)),
                ],
              ),
              const SizedBox(height: 18),
              if (_isRegister) ...[
                TextField(
                  controller: _nameCtrl,
                  decoration: const InputDecoration(labelText: 'Business or Trader Name', prefixIcon: Icon(Icons.storefront_outlined)),
                ),
                const SizedBox(height: 12),
              ],
              TextField(
                controller: _phoneCtrl,
                keyboardType: TextInputType.phone,
                decoration: const InputDecoration(labelText: 'Mobile Money Phone', prefixIcon: Icon(Icons.phone_android)),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _passCtrl,
                obscureText: true,
                decoration: const InputDecoration(labelText: 'Password', prefixIcon: Icon(Icons.lock_outline)),
              ),
              if (_error != null) ...[
                const SizedBox(height: 12),
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: PaysenceTheme.dangerSoft,
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Text(_error!, style: const TextStyle(color: PaysenceTheme.danger, fontSize: 13)),
                ),
              ],
              const SizedBox(height: 18),
              ElevatedButton(
                onPressed: _loading ? null : _submit,
                child: _loading
                    ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                    : Text(_isRegister ? 'Create Account' : 'Sign In'),
              ),
              const SizedBox(height: 10),
              TextButton(
                onPressed: _loading ? null : () => setState(() => _isRegister = !_isRegister),
                child: Text(_isRegister ? 'Already have an account? Sign In' : 'New trader? Create an account'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
