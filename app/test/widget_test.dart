import 'package:flutter_test/flutter_test.dart';
import 'package:paysence/main.dart';

void main() {
  testWidgets('PaysenceApp renders login screen', (WidgetTester tester) async {
    await tester.pumpWidget(const PaysenceApp());
    expect(find.text('Paysence'), findsOneWidget);
    expect(find.text('One-Tap Demo Trader (90-Day Data)'), findsOneWidget);
  });
}
