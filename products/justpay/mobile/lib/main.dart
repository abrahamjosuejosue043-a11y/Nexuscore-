import 'package:flutter/material.dart';

void main() {
  runApp(const JustPayApp());
}

class JustPayApp extends StatelessWidget {
  const JustPayApp({super.key});

  @override
  Widget build(BuildContext context) {
    const navy = Color(0xFF153E5C);
    return MaterialApp(
      title: 'JustPay',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: navy),
        scaffoldBackgroundColor: const Color(0xFFF4F7F8),
        useMaterial3: true,
      ),
      home: const JustPayHomePage(),
    );
  }
}

class JustPayHomePage extends StatelessWidget {
  const JustPayHomePage({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('JustPay'),
        backgroundColor: Colors.white,
        foregroundColor: const Color(0xFF153E5C),
      ),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 480),
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Container(
                  width: 64,
                  height: 64,
                  decoration: BoxDecoration(
                    color: const Color(0xFF153E5C),
                    borderRadius: BorderRadius.circular(18),
                  ),
                  child: const Icon(
                    Icons.shopping_cart_outlined,
                    color: Colors.white,
                    size: 32,
                  ),
                ),
                const SizedBox(height: 24),
                const Text(
                  'Compre melhor. Gaste com inteligência.',
                  style: TextStyle(fontSize: 28, fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 12),
                const Text(
                  'Planeje suas compras, acompanhe seu orçamento e confira os preços. Estamos preparando a primeira versão do JustPay.',
                  style: TextStyle(fontSize: 16, height: 1.5, color: Colors.black54),
                ),
                const SizedBox(height: 24),
                const Chip(
                  avatar: Icon(Icons.construction_outlined, size: 18),
                  label: Text('Fundação em desenvolvimento'),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
