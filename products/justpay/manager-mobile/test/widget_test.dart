import 'package:flutter_test/flutter_test.dart';
import 'package:justpay_manager/main.dart';

void main() {
  testWidgets('Manager renders sign-in screen without requiring live Supabase initialization', (tester) async {
    await tester.pumpWidget(const JustPayManagerApp(testMode: true));
    expect(find.text('Centro de comando'), findsOneWidget);
    expect(find.text('E-mail'), findsOneWidget);
    expect(find.text('Senha'), findsOneWidget);
  });
}
