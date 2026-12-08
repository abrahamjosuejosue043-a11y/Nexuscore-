import 'package:flutter_test/flutter_test.dart';
import 'package:justpay_manager/main.dart';

void main() {
  test('Android app targets the official JustPay Manager portal', () {
    expect(portalUrl, 'https://justpay-manager-portal.onrender.com/');
  });
}
