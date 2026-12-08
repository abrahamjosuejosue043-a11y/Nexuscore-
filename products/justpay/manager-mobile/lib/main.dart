import 'package:flutter/material.dart';
import 'package:webview_flutter/webview_flutter.dart';

const _portalUrl = 'https://justpay-manager-portal.onrender.com/';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const JustPayManagerApp());
}

class JustPayManagerApp extends StatelessWidget {
  const JustPayManagerApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'JustPay Manager',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        useMaterial3: true,
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF12344A)),
        scaffoldBackgroundColor: const Color(0xFF12344A),
      ),
      home: const ManagerPortalPage(),
    );
  }
}

class ManagerPortalPage extends StatefulWidget {
  const ManagerPortalPage({super.key});

  @override
  State<ManagerPortalPage> createState() => _ManagerPortalPageState();
}

class _ManagerPortalPageState extends State<ManagerPortalPage> {
  late final WebViewController _controller;
  int _progress = 0;
  bool _loading = true;
  bool _failed = false;

  @override
  void initState() {
    super.initState();
    _controller = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..setBackgroundColor(const Color(0xFFFFFFFF))
      ..setNavigationDelegate(
        NavigationDelegate(
          onProgress: (progress) {
            if (!mounted) return;
            setState(() {
              _progress = progress;
              _loading = progress < 100;
            });
          },
          onPageStarted: (_) {
            if (!mounted) return;
            setState(() {
              _loading = true;
              _failed = false;
              _progress = 0;
            });
          },
          onPageFinished: (_) {
            if (!mounted) return;
            setState(() {
              _loading = false;
              _progress = 100;
              _failed = false;
            });
          },
          onWebResourceError: (error) {
            if (error.isForMainFrame != false && mounted) {
              setState(() {
                _loading = false;
                _failed = true;
              });
            }
          },
        ),
      )
      ..loadRequest(Uri.parse(_portalUrl));
  }

  Future<void> _reload() async {
    setState(() {
      _failed = false;
      _loading = true;
      _progress = 0;
    });
    await _controller.reload();
  }

  Future<void> _handleBack() async {
    if (await _controller.canGoBack()) {
      await _controller.goBack();
    } else if (mounted) {
      // Keep the portal open rather than unexpectedly closing the app.
    }
  }

  @override
  Widget build(BuildContext context) {
    return PopScope(
      canPop: false,
      onPopInvoked: (didPop) async {
        if (!didPop) await _handleBack();
      },
      child: Scaffold(
        body: SafeArea(
          top: false,
          child: Stack(
            children: [
              Positioned.fill(child: WebViewWidget(controller: _controller)),
              if (_loading)
                Positioned(
                  top: 0,
                  left: 0,
                  right: 0,
                  child: LinearProgressIndicator(
                    value: _progress == 0 ? null : _progress / 100,
                    minHeight: 2,
                    backgroundColor: Colors.transparent,
                    color: const Color(0xFF35C6A0),
                  ),
                ),
              if (_failed)
                Positioned.fill(
                  child: ColoredBox(
                    color: const Color(0xFFF5F7F9),
                    child: Center(
                      child: Padding(
                        padding: const EdgeInsets.all(28),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            const Icon(Icons.cloud_off_rounded, size: 54, color: Color(0xFF12344A)),
                            const SizedBox(height: 16),
                            const Text(
                              'Não foi possível abrir o JustPay Manager',
                              textAlign: TextAlign.center,
                              style: TextStyle(fontSize: 20, fontWeight: FontWeight.w700),
                            ),
                            const SizedBox(height: 8),
                            const Text(
                              'Verifique sua conexão e tente novamente. O aplicativo acessa o portal oficial.',
                              textAlign: TextAlign.center,
                            ),
                            const SizedBox(height: 20),
                            FilledButton.icon(
                              onPressed: _reload,
                              icon: const Icon(Icons.refresh),
                              label: const Text('Tentar novamente'),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}
