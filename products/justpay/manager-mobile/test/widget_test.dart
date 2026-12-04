import 'package:flutter_test/flutter_test.dart';
import 'package:justpay_manager/main.dart';

void main() {
  testWidgets('Manager shows configuration guidance without client credentials', (tester) async {
    await tester.pumpWidget(const JustPayManagerApp());
    expect(find.text('JustPay Manager'), findsOneWidget);
    expect(find.textContaining('SUPABASE_URL'), findsOneWidget);
  });
}
