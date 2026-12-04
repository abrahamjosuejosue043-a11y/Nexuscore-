import 'package:flutter_test/flutter_test.dart';
import 'package:justpay/main.dart';

void main() {
  testWidgets('JustPay shows sign-in and registration entry points', (tester) async {
    await tester.pumpWidget(const JustPayApp(testMode: true));
    await tester.pumpAndSettle();
    expect(find.text('JUSTPAY'), findsOneWidget);
    expect(find.text('Entrar'), findsOneWidget);
    expect(find.text('Criar uma conta gratuita'), findsOneWidget);
  });
}
