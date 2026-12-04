import 'package:flutter_test/flutter_test.dart';
import 'package:justpay/main.dart';

void main() {
  testWidgets('JustPay opens the consumer home screen', (tester) async {
    await tester.pumpWidget(const JustPayApp());
    await tester.pumpAndSettle();

    expect(find.text('JUSTPAY'), findsOneWidget);
    expect(find.text('Olá! Vamos comprar\ncom inteligência?'), findsOneWidget);
    expect(find.text('Definir meu orçamento'), findsOneWidget);
  });
}
