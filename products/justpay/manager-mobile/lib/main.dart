import 'package:flutter/material.dart';
import 'package:supabase_flutter/supabase_flutter.dart';

const _navy = Color(0xFF102B43);
const _blue = Color(0xFF1D5872);
const _mint = Color(0xFF8FE0C4);
const _url = 'https://arqkeckbndgtjuzsdbyd.supabase.co';
// Publishable client key: safe for mobile apps when Supabase RLS is correctly configured.
const _key = 'sb_publishable_l0npkov-5vBmGEwMx5DTag_mpbTg5yM';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  if (_url.isNotEmpty && _key.isNotEmpty) {
    await Supabase.initialize(url: _url, anonKey: _key);
  }
  runApp(const JustPayManagerApp());
}

class JustPayManagerApp extends StatelessWidget {
  final bool testMode;
  const JustPayManagerApp({super.key, this.testMode = false});

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'JustPay Manager',
    debugShowCheckedModeBanner: false,
    theme: ThemeData(
      useMaterial3: true,
      colorScheme: ColorScheme.fromSeed(seedColor: _blue),
      scaffoldBackgroundColor: const Color(0xFFF3F6F8),
      appBarTheme: const AppBarTheme(backgroundColor: Color(0xFFF3F6F8), foregroundColor: _navy),
    ),
    home: testMode
      ? const _LoginPage()
      : (_url.isEmpty || _key.isEmpty
          ? const _ConfigurationPage()
          : const _SessionGate()),
  );
}

class _ConfigurationPage extends StatelessWidget {
  const _ConfigurationPage();

  @override
  Widget build(BuildContext context) => const Scaffold(
    body: Center(child: Padding(
      padding: EdgeInsets.all(28),
      child: Column(mainAxisSize: MainAxisSize.min, children: [
        Icon(Icons.admin_panel_settings_rounded, size: 58, color: _blue),
        SizedBox(height: 18),
        Text('JustPay Manager', style: TextStyle(fontSize: 25, fontWeight: FontWeight.w800, color: _navy)),
        SizedBox(height: 10),
        Text('Este APK precisa ser compilado com SUPABASE_URL e SUPABASE_ANON_KEY para habilitar o login seguro.', textAlign: TextAlign.center),
      ]),
    )),
  );
}

class _SessionGate extends StatelessWidget {
  const _SessionGate();

  @override
  Widget build(BuildContext context) => StreamBuilder<AuthState>(
    stream: Supabase.instance.client.auth.onAuthStateChange,
    builder: (context, snapshot) {
      final session = Supabase.instance.client.auth.currentSession;
      return session == null ? const _LoginPage() : const _ManagerAccessPage();
    },
  );
}

class _LoginPage extends StatefulWidget {
  const _LoginPage();

  @override
  State<_LoginPage> createState() => _LoginPageState();
}

class _LoginPageState extends State<_LoginPage> {
  final _email = TextEditingController();
  final _password = TextEditingController();
  bool _busy = false;
  String? _error;

  @override
  void dispose() { _email.dispose(); _password.dispose(); super.dispose(); }

  Future<void> _signIn() async {
    setState(() { _busy = true; _error = null; });
    try {
      final response = await Supabase.instance.client.auth.signInWithPassword(
        email: _email.text.trim(), password: _password.text,
      );
      final user = response.user;
      if (user == null) throw const AuthException('Conta não encontrada.');
      final membership = await Supabase.instance.client
        .from('manager_memberships')
        .select('role, active')
        .eq('auth_user_id', user.id)
        .eq('active', true)
        .maybeSingle();
      if (membership == null) {
        await Supabase.instance.client.auth.signOut();
        throw const AuthException('Conta sem autorização ativa no Manager.');
      }
    } on AuthException catch (e) {
      setState(() => _error = e.message);
    } catch (_) {
      setState(() => _error = 'Não foi possível validar a autorização. Verifique a conexão e o banco.');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(child: Center(child: SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: ConstrainedBox(constraints: const BoxConstraints(maxWidth: 430), child: Card(
        elevation: 0, color: Colors.white, shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(28)),
        child: Padding(padding: const EdgeInsets.all(25), child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          const CircleAvatar(radius: 31, backgroundColor: _navy, child: Icon(Icons.admin_panel_settings_rounded, color: _mint, size: 31)),
          const SizedBox(height: 20),
          const Text('JUSTPAY MANAGER', textAlign: TextAlign.center, style: TextStyle(letterSpacing: 2, fontSize: 11, color: _blue, fontWeight: FontWeight.w900)),
          const SizedBox(height: 8),
          const Text('Centro de comando', textAlign: TextAlign.center, style: TextStyle(fontSize: 27, color: _navy, fontWeight: FontWeight.w800)),
          const SizedBox(height: 8),
          const Text('Acesso exclusivo para membros autorizados.', textAlign: TextAlign.center, style: TextStyle(color: Colors.black54)),
          const SizedBox(height: 26),
          TextField(controller: _email, keyboardType: TextInputType.emailAddress, decoration: const InputDecoration(labelText: 'E-mail', border: OutlineInputBorder())),
          const SizedBox(height: 13),
          TextField(controller: _password, obscureText: true, decoration: const InputDecoration(labelText: 'Senha', border: OutlineInputBorder()), onSubmitted: (_) => _signIn()),
          if (_error != null) Padding(padding: const EdgeInsets.only(top: 12), child: Text(_error!, style: const TextStyle(color: Colors.red))),
          const SizedBox(height: 18),
          FilledButton(onPressed: _busy ? null : _signIn, style: FilledButton.styleFrom(backgroundColor: _navy, padding: const EdgeInsets.all(16)), child: Text(_busy ? 'Validando...' : 'Entrar')),
        ])),
      )),
    ))),
  );
}

class _ManagerAccessPage extends StatefulWidget {
  const _ManagerAccessPage();

  @override
  State<_ManagerAccessPage> createState() => _ManagerAccessPageState();
}

class _ManagerAccessPageState extends State<_ManagerAccessPage> {
  late Future<Map<String, dynamic>?> _membership;

  @override
  void initState() { super.initState(); _membership = _loadMembership(); }

  Future<Map<String, dynamic>?> _loadMembership() async {
    final user = Supabase.instance.client.auth.currentUser;
    if (user == null) return null;
    return Supabase.instance.client.from('manager_memberships')
      .select('role, active').eq('auth_user_id', user.id).eq('active', true).maybeSingle();
  }

  @override
  Widget build(BuildContext context) => FutureBuilder<Map<String, dynamic>?>(
    future: _membership,
    builder: (context, snapshot) {
      if (snapshot.connectionState != ConnectionState.done) return const Scaffold(body: Center(child: CircularProgressIndicator()));
      if (snapshot.hasError || snapshot.data == null) {
        final message = snapshot.hasError
          ? 'O login foi aceito, mas não foi possível consultar as permissões no banco. Verifique a conexão e as políticas RLS.'
          : 'O login foi aceito, mas esta conta ainda não possui uma autorização ativa no JustPay Manager. O proprietário precisa ser cadastrado em manager_memberships.';
        return Scaffold(
          body: SafeArea(
            child: Center(
              child: Padding(
                padding: const EdgeInsets.all(28),
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 430),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const Icon(Icons.admin_panel_settings_outlined, size: 54, color: _blue),
                      const SizedBox(height: 18),
                      const Text('Acesso não autorizado', style: TextStyle(fontSize: 23, fontWeight: FontWeight.w800, color: _navy)),
                      const SizedBox(height: 12),
                      Text(message, textAlign: TextAlign.center, style: const TextStyle(color: Colors.black54, height: 1.4)),
                      const SizedBox(height: 22),
                      FilledButton(
                        onPressed: () async { await Supabase.instance.client.auth.signOut(); },
                        child: const Text('Voltar ao login'),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        );
      }
      final role = snapshot.data!['role'] as String;
      return Scaffold(
        appBar: AppBar(
          title: const Text('JustPay Manager', style: TextStyle(fontWeight: FontWeight.w800)),
          actions: [IconButton(onPressed: () async { await Supabase.instance.client.auth.signOut(); if (mounted) setState(() {}); }, icon: const Icon(Icons.logout_rounded))],
        ),
        body: ListView(padding: const EdgeInsets.all(20), children: [
          Container(padding: const EdgeInsets.all(22), decoration: BoxDecoration(gradient: const LinearGradient(colors: [_navy, _blue]), borderRadius: BorderRadius.circular(24)), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            const Text('AMBIENTE RESTRITO', style: TextStyle(color: _mint, fontSize: 10, letterSpacing: 1.5, fontWeight: FontWeight.w900)),
            const SizedBox(height: 10),
            const Text('Painel de gestão', style: TextStyle(color: Colors.white, fontSize: 25, fontWeight: FontWeight.w800)),
            const SizedBox(height: 5),
            Text('Acesso autorizado · perfil $role', style: const TextStyle(color: Colors.white70)),
          ])),
          const SizedBox(height: 20),
          const Text('Módulos administrativos', style: TextStyle(fontSize: 19, color: _navy, fontWeight: FontWeight.w800)),
          const SizedBox(height: 12),
          const _ModuleTile(Icons.insights_rounded, 'Visão geral', 'Indicadores agregados, sem dados pessoais de compras.'),
          const _ModuleTile(Icons.people_alt_outlined, 'Usuários', 'Gestão de contas e permissões de acesso.'),
          const _ModuleTile(Icons.price_check_rounded, 'Catálogo e preços', 'Revisão de produtos e observações de preços.'),
          const _ModuleTile(Icons.assessment_outlined, 'Relatórios', 'Relatórios coletivos e estatísticas verificadas.'),
          const _ModuleTile(Icons.account_balance_wallet_outlined, 'Financeiro', 'Receitas, despesas e contribuições confirmadas.'),
          const _ModuleTile(Icons.groups_2_outlined, 'Equipe e permissões', 'Acesso individual por função.'),
          const _ModuleTile(Icons.security_outlined, 'Auditoria e segurança', 'Histórico de ações administrativas.'),
          const SizedBox(height: 12),
          const Text('Os módulos exibem a estrutura inicial. Dados e operações serão liberados conforme a implementação e as permissões do banco.', style: TextStyle(color: Colors.black54, height: 1.4, fontSize: 12)),
        ]),
      );
    },
  );
}

class _ModuleTile extends StatelessWidget {
  final IconData icon;
  final String title;
  final String subtitle;
  const _ModuleTile(this.icon, this.title, this.subtitle);

  @override
  Widget build(BuildContext context) => Card(
    elevation: 0, color: Colors.white, margin: const EdgeInsets.only(bottom: 10),
    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(17), side: const BorderSide(color: Color(0xFFE5ECEF))),
    child: ListTile(leading: CircleAvatar(backgroundColor: const Color(0xFFE4F5EF), child: Icon(icon, color: _blue)), title: Text(title, style: const TextStyle(fontWeight: FontWeight.w800, color: _navy)), subtitle: Text(subtitle, style: const TextStyle(fontSize: 11))),
  );
}
