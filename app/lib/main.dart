import 'package:flutter/material.dart';
import 'screens/home_shell.dart';
import 'screens/login_screen.dart';
import 'services/api_client.dart';
import 'theme/paysence_theme.dart';

void main() {
  runApp(const PaysenceApp());
}

class PaysenceApp extends StatefulWidget {
  const PaysenceApp({super.key});

  @override
  State<PaysenceApp> createState() => _PaysenceAppState();
}

class _PaysenceAppState extends State<PaysenceApp> {
  final PaysenceApiClient _api = PaysenceApiClient();
  bool _authenticated = false;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Paysence',
      debugShowCheckedModeBanner: false,
      theme: PaysenceTheme.lightTheme,
      home: _authenticated
          ? HomeShell(
              api: _api,
              onSignOut: () {
                _api.token = null;
                setState(() => _authenticated = false);
              },
            )
          : LoginScreen(
              api: _api,
              onAuthenticated: () => setState(() => _authenticated = true),
            ),
    );
  }
}
