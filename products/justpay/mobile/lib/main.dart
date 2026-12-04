import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

const _navy = Color(0xFF102B43);
const _blue = Color(0xFF1D5872);
const _mint = Color(0xFF8FE0C4);
const _canvas = Color(0xFFF4F7F8);

void main() => runApp(const JustPayApp());

class JustPayApp extends StatelessWidget {
  const JustPayApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'JustPay',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        useMaterial3: true,
        scaffoldBackgroundColor: _canvas,
        colorScheme: ColorScheme.fromSeed(seedColor: _blue, brightness: Brightness.light),
        fontFamily: 'Roboto',
        appBarTheme: const AppBarTheme(
          backgroundColor: _canvas,
          foregroundColor: _navy,
          elevation: 0,
          centerTitle: false,
        ),
      ),
      home: const JustPayHomePage(),
    );
  }
}

class JustPayHomePage extends StatefulWidget {
  const JustPayHomePage({super.key});

  @override
  State<JustPayHomePage> createState() => _JustPayHomePageState();
}

class _JustPayHomePageState extends State<JustPayHomePage> with TickerProviderStateMixin {
  int _tab = 0;
  bool _sounds = true;
  bool _haptics = true;
  late final AnimationController _intro = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 850),
  )..forward();

  @override
  void dispose() {
    _intro.dispose();
    super.dispose();
  }

  Future<void> _feedback() async {
    if (_haptics) {
      await HapticFeedback.selectionClick();
    }
    if (_sounds) {
      try {
        await SystemSound.play(SystemSoundType.click);
      } catch (_) {
        // Some Android devices disable system click sounds.
      }
    }
  }

  void _showMessage(String message) {
    _feedback();
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(SnackBar(
        content: Text(message),
        behavior: SnackBarBehavior.floating,
        backgroundColor: _navy,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
      ));
  }

  @override
  Widget build(BuildContext context) {
    final pages = [
      _home(),
      _simplePage(Icons.checklist_rounded, 'Minha lista', 'Sua lista inteligente aparecerá aqui.'),
      _simplePage(Icons.map_outlined, 'Mapa de preços', 'Encontre mercados e compare preços verificados.'),
      _settings(),
    ];

    return Scaffold(
      body: SafeArea(
        child: FadeTransition(
          opacity: CurvedAnimation(parent: _intro, curve: Curves.easeOut),
          child: SlideTransition(
            position: Tween<Offset>(begin: const Offset(0, .025), end: Offset.zero)
                .animate(CurvedAnimation(parent: _intro, curve: Curves.easeOutCubic)),
            child: AnimatedSwitcher(
              duration: const Duration(milliseconds: 280),
              switchInCurve: Curves.easeOutCubic,
              switchOutCurve: Curves.easeInCubic,
              child: KeyedSubtree(key: ValueKey(_tab), child: pages[_tab]),
            ),
          ),
        ),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tab,
        onDestinationSelected: (value) {
          _feedback();
          setState(() => _tab = value);
        },
        backgroundColor: Colors.white,
        indicatorColor: _mint.withValues(alpha: .42),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.home_outlined), selectedIcon: Icon(Icons.home_rounded), label: 'Início'),
          NavigationDestination(icon: Icon(Icons.checklist_outlined), selectedIcon: Icon(Icons.checklist_rounded), label: 'Lista'),
          NavigationDestination(icon: Icon(Icons.map_outlined), selectedIcon: Icon(Icons.map_rounded), label: 'Mapa'),
          NavigationDestination(icon: Icon(Icons.tune_rounded), selectedIcon: Icon(Icons.tune_rounded), label: 'Ajustes'),
        ],
      ),
    );
  }

  Widget _home() {
    return CustomScrollView(
      key: const PageStorageKey('home'),
      slivers: [
        SliverPadding(
          padding: const EdgeInsets.fromLTRB(22, 18, 22, 28),
          sliver: SliverList(
            delegate: SliverChildListDelegate([
              Row(
                children: [
                  Container(
                    width: 46,
                    height: 46,
                    decoration: BoxDecoration(
                      gradient: const LinearGradient(colors: [_navy, _blue]),
                      borderRadius: BorderRadius.circular(15),
                      boxShadow: [BoxShadow(color: _blue.withValues(alpha: .20), blurRadius: 16, offset: const Offset(0, 7))],
                    ),
                    child: const Icon(Icons.shopping_basket_rounded, color: Colors.white, size: 24),
                  ),
                  const SizedBox(width: 12),
                  const Expanded(
                    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      Text('JUSTPAY', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w900, letterSpacing: 2.1, color: _blue)),
                      Text('Seu dinheiro, sob controle', style: TextStyle(fontSize: 15, fontWeight: FontWeight.w700, color: _navy)),
                    ]),
                  ),
                  IconButton(
                    tooltip: 'Notificações',
                    onPressed: () => _showMessage('Você está em dia. Não há alertas novos.'),
                    icon: const Icon(Icons.notifications_none_rounded, color: _navy),
                  ),
                ],
              ),
              const SizedBox(height: 30),
              const Text('Olá! Vamos comprar\ncom inteligência?', style: TextStyle(fontSize: 29, height: 1.13, fontWeight: FontWeight.w800, letterSpacing: -.8, color: _navy)),
              const SizedBox(height: 9),
              Text('Planeje antes de comprar. Acompanhe cada escolha.', style: TextStyle(fontSize: 14, height: 1.45, color: _navy.withValues(alpha: .62))),
              const SizedBox(height: 23),
              _budgetCard(),
              const SizedBox(height: 22),
              Row(
                children: [
                  const Expanded(child: Text('Acesso rápido', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w800, color: _navy))),
                  Text('Tudo em um lugar', style: TextStyle(fontSize: 11, color: _navy.withValues(alpha: .52))),
                ],
              ),
              const SizedBox(height: 13),
              Row(children: [
                Expanded(child: _quickAction(Icons.add_shopping_cart_rounded, 'Nova compra', 'Controle seu carrinho', _mint, () => _showMessage('O controle de carrinho será ativado na próxima etapa.'))),
                const SizedBox(width: 12),
                Expanded(child: _quickAction(Icons.document_scanner_outlined, 'Ler cupom', 'Conferir valores', const Color(0xFFD9EAF4), () => _showMessage('A leitura e auditoria fiscal estão em desenvolvimento.'))),
              ]),
              const SizedBox(height: 12),
              Row(children: [
                Expanded(child: _quickAction(Icons.playlist_add_check_rounded, 'Minha lista', 'Não esqueça nada', const Color(0xFFFCE9CC), () { setState(() => _tab = 1); })),
                const SizedBox(width: 12),
                Expanded(child: _quickAction(Icons.storefront_outlined, 'Ver mercados', 'Compare preços', const Color(0xFFE6E0F5), () { setState(() => _tab = 2); })),
              ]),
              const SizedBox(height: 25),
              Container(
                padding: const EdgeInsets.all(18),
                decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(22), border: Border.all(color: const Color(0xFFE6ECEF))),
                child: Row(children: [
                  Container(width: 42, height: 42, decoration: BoxDecoration(color: _mint.withValues(alpha: .35), borderRadius: BorderRadius.circular(14)), child: const Icon(Icons.lightbulb_outline_rounded, color: _blue)),
                  const SizedBox(width: 13),
                  const Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text('Uma compra mais consciente', style: TextStyle(fontWeight: FontWeight.w800, color: _navy, fontSize: 14)),
                    SizedBox(height: 4),
                    Text('Defina seu orçamento antes de sair de casa.', style: TextStyle(color: Colors.black54, fontSize: 12, height: 1.35)),
                  ])),
                  const Icon(Icons.arrow_forward_ios_rounded, size: 14, color: _blue),
                ]),
              ),
            ]),
          ),
        ),
      ],
    );
  }

  Widget _budgetCard() {
    return Container(
      padding: const EdgeInsets.all(21),
      decoration: BoxDecoration(
        gradient: const LinearGradient(begin: Alignment.topLeft, end: Alignment.bottomRight, colors: [_navy, _blue]),
        borderRadius: BorderRadius.circular(25),
        boxShadow: [BoxShadow(color: _navy.withValues(alpha: .18), blurRadius: 22, offset: const Offset(0, 12))],
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          const Expanded(child: Text('ORÇAMENTO DA COMPRA', style: TextStyle(color: Colors.white70, fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.5))),
          Container(padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6), decoration: BoxDecoration(color: Colors.white.withValues(alpha: .12), borderRadius: BorderRadius.circular(20)), child: const Text('AO SEU CONTROLE', style: TextStyle(color: _mint, fontSize: 9, fontWeight: FontWeight.w800, letterSpacing: .7))),
        ]),
        const SizedBox(height: 16),
        const Text('Ainda não definido', style: TextStyle(color: Colors.white, fontSize: 24, fontWeight: FontWeight.w800, letterSpacing: -.5)),
        const SizedBox(height: 5),
        const Text('Crie um limite para acompanhar seus gastos em tempo real.', style: TextStyle(color: Colors.white70, fontSize: 12, height: 1.45)),
        const SizedBox(height: 19),
        TweenAnimationBuilder<double>(
          tween: Tween(begin: 0, end: 1),
          duration: const Duration(milliseconds: 900),
          curve: Curves.easeOutCubic,
          builder: (context, value, _) => ClipRRect(
            borderRadius: BorderRadius.circular(20),
            child: LinearProgressIndicator(value: value * 0, minHeight: 7, backgroundColor: Colors.white.withValues(alpha: .18), valueColor: const AlwaysStoppedAnimation(_mint)),
          ),
        ),
        const SizedBox(height: 17),
        SizedBox(
          width: double.infinity,
          child: FilledButton(
            onPressed: () => _showMessage('A configuração do orçamento será conectada ao seu perfil.'),
            style: FilledButton.styleFrom(backgroundColor: _mint, foregroundColor: _navy, padding: const EdgeInsets.symmetric(vertical: 14), shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(13))),
            child: const Text('Definir meu orçamento', style: TextStyle(fontWeight: FontWeight.w800)),
          ),
        ),
      ]),
    );
  }

  Widget _quickAction(IconData icon, String title, String subtitle, Color tint, VoidCallback onTap) {
    return Material(
      color: Colors.white,
      borderRadius: BorderRadius.circular(19),
      child: InkWell(
        onTap: () { _feedback(); onTap(); },
        borderRadius: BorderRadius.circular(19),
        child: Container(
          constraints: const BoxConstraints(minHeight: 112),
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(borderRadius: BorderRadius.circular(19), border: Border.all(color: const Color(0xFFE6ECEF))),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Container(width: 37, height: 37, decoration: BoxDecoration(color: tint, borderRadius: BorderRadius.circular(12)), child: Icon(icon, color: _navy, size: 20)),
            const SizedBox(height: 11),
            Text(title, style: const TextStyle(fontWeight: FontWeight.w800, color: _navy, fontSize: 13)),
            const SizedBox(height: 3),
            Text(subtitle, style: TextStyle(color: _navy.withValues(alpha: .55), fontSize: 10)),
          ]),
        ),
      ),
    );
  }

  Widget _simplePage(IconData icon, String title, String description) {
    return Padding(
      padding: const EdgeInsets.all(24),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        const SizedBox(height: 20),
        const Text('JUSTPAY', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w900, letterSpacing: 2, color: _blue)),
        const SizedBox(height: 20),
        Text(title, style: const TextStyle(fontSize: 29, fontWeight: FontWeight.w800, color: _navy)),
        const SizedBox(height: 8),
        Text(description, style: const TextStyle(color: Colors.black54, height: 1.5)),
        const Spacer(),
        Center(child: Container(width: 116, height: 116, decoration: BoxDecoration(color: _mint.withValues(alpha: .35), borderRadius: BorderRadius.circular(34)), child: Icon(icon, size: 52, color: _blue))),
        const SizedBox(height: 20),
        const Center(child: Text('Estamos preparando esta experiência.', style: TextStyle(color: _navy, fontWeight: FontWeight.w700))),
        const SizedBox(height: 8),
        const Center(child: Text('Esta área será ativada nas próximas etapas.', style: TextStyle(color: Colors.black45, fontSize: 12))),
        const Spacer(),
      ]),
    );
  }

  Widget _settings() {
    return ListView(
      padding: const EdgeInsets.fromLTRB(22, 28, 22, 32),
      children: [
        const Text('Ajustes', style: TextStyle(fontSize: 29, fontWeight: FontWeight.w800, color: _navy)),
        const SizedBox(height: 8),
        const Text('Personalize a experiência do JustPay.', style: TextStyle(color: Colors.black54)),
        const SizedBox(height: 24),
        _settingTile(Icons.volume_up_outlined, 'Sons da interface', 'Sons curtos ao tocar nos controles', _sounds, (v) => setState(() => _sounds = v)),
        const SizedBox(height: 10),
        _settingTile(Icons.vibration_rounded, 'Resposta tátil', 'Pequenas vibrações ao interagir', _haptics, (v) => setState(() => _haptics = v)),
        const SizedBox(height: 20),
        Container(
          padding: const EdgeInsets.all(18),
          decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(18), border: Border.all(color: const Color(0xFFE6ECEF))),
          child: const Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text('JustPay', style: TextStyle(fontWeight: FontWeight.w800, color: _navy)),
            SizedBox(height: 5),
            Text('Versão inicial 0.1.0', style: TextStyle(color: Colors.black54, fontSize: 12)),
            SizedBox(height: 8),
            Text('Aplicativo gratuito em desenvolvimento.', style: TextStyle(color: Colors.black54, fontSize: 12)),
          ]),
        ),
      ],
    );
  }

  Widget _settingTile(IconData icon, String title, String subtitle, bool value, ValueChanged<bool> onChanged) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 15, vertical: 12),
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(17), border: Border.all(color: const Color(0xFFE6ECEF))),
      child: Row(children: [
        Icon(icon, color: _blue),
        const SizedBox(width: 13),
        Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(title, style: const TextStyle(fontWeight: FontWeight.w700, color: _navy)),
          const SizedBox(height: 3),
          Text(subtitle, style: const TextStyle(color: Colors.black54, fontSize: 11)),
        ])),
        Switch(value: value, onChanged: onChanged),
      ]),
    );
  }
}
