import 'package:flutter/material.dart';
import '../services/api_client.dart';
import '../theme/paysence_theme.dart';
import 'alerts_screen.dart';
import 'dashboard_screen.dart';
import 'settings_screen.dart';
import 'transactions_screen.dart';

class HomeShell extends StatefulWidget {
  final PaysenceApiClient api;
  final VoidCallback onSignOut;

  const HomeShell({
    super.key,
    required this.api,
    required this.onSignOut,
  });

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int _tab = 0;
  bool _loading = true;
  Map<String, dynamic>? _forecast;
  Map<String, dynamic>? _advice;
  List<Map<String, dynamic>> _transactions = [];
  List<Map<String, dynamic>> _alerts = [];

  @override
  void initState() {
    super.initState();
    _loadAll();
  }

  Future<void> _loadAll() async {
    setState(() => _loading = true);
    try {
      final results = await Future.wait([
        widget.api.getForecast(),
        widget.api.getLatestAdvice(),
        widget.api.getTransactions(),
        widget.api.getAlerts(),
      ]);
      if (!mounted) return;
      setState(() {
        _forecast = results[0] as Map<String, dynamic>;
        _advice = results[1] as Map<String, dynamic>;
        _transactions = results[2] as List<Map<String, dynamic>>;
        _alerts = results[3] as List<Map<String, dynamic>>;
      });
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Sync error: $e')),
        );
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _loadSample() async {
    setState(() => _loading = true);
    try {
      await widget.api.importSampleData();
      await _loadAll();
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final openAlerts = _alerts.where((a) => a['status'] == 'open').toList();

    final titles = ['Paysence', 'Transactions', 'Alerts', 'Settings'];

    return Scaffold(
      appBar: AppBar(
        title: Text(titles[_tab]),
      ),
      body: IndexedStack(
        index: _tab,
        children: [
          DashboardScreen(
            api: widget.api,
            forecast: _forecast,
            advice: _advice,
            transactions: _transactions,
            openAlerts: openAlerts,
            loading: _loading,
            onRefresh: _loadAll,
            onOpenAlerts: () => setState(() => _tab = 2),
            onLoadSample: _loadSample,
          ),
          TransactionsScreen(
            api: widget.api,
            transactions: _transactions,
            onUpdated: _loadAll,
          ),
          AlertsScreen(
            api: widget.api,
            alerts: _alerts,
            onUpdated: _loadAll,
          ),
          SettingsScreen(
            api: widget.api,
            onReloadSample: _loadSample,
            onSignOut: widget.onSignOut,
          ),
        ],
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tab,
        onDestinationSelected: (idx) => setState(() => _tab = idx),
        backgroundColor: Colors.white,
        indicatorColor: PaysenceTheme.emerald.withValues(alpha: 0.14),
        destinations: [
          const NavigationDestination(
            icon: Icon(Icons.space_dashboard_outlined),
            selectedIcon: Icon(Icons.space_dashboard, color: PaysenceTheme.forest),
            label: 'Dashboard',
          ),
          const NavigationDestination(
            icon: Icon(Icons.receipt_long_outlined),
            selectedIcon: Icon(Icons.receipt_long, color: PaysenceTheme.forest),
            label: 'Activity',
          ),
          NavigationDestination(
            icon: Badge(
              isLabelVisible: openAlerts.isNotEmpty,
              label: Text('${openAlerts.length}'),
              child: const Icon(Icons.notifications_outlined),
            ),
            selectedIcon: Badge(
              isLabelVisible: openAlerts.isNotEmpty,
              label: Text('${openAlerts.length}'),
              child: const Icon(Icons.notifications, color: PaysenceTheme.forest),
            ),
            label: 'Alerts',
          ),
          const NavigationDestination(
            icon: Icon(Icons.tune_outlined),
            selectedIcon: Icon(Icons.tune, color: PaysenceTheme.forest),
            label: 'Settings',
          ),
        ],
      ),
    );
  }
}
