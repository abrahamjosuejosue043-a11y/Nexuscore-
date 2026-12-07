import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:pdf/widgets.dart' as pw;
import 'package:printing/printing.dart';
import 'package:supabase_flutter/supabase_flutter.dart';

const _navy = Color(0xFF102B43);
const _blue = Color(0xFF1D5872);
const _mint = Color(0xFF8FE0C4);
const _url = 'https://arqkeckbndgtjuzsdbyd.supabase.co';
// Publishable client key: safe for mobile apps when Supabase RLS is correctly configured.
const _key = 'sb_publishable_l0npkov-5vBmGEwMx5DTag_mpbTg5yM';
const _apiBaseUrl = String.fromEnvironment('JUSTPAY_API_BASE_URL', defaultValue: 'https://justpay-ai-api-cs2f.onrender.com');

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
          _ModuleTile(Icons.hub_outlined, 'Central de dados', 'Usuários, compras recebidas, validação e inteligência comercial.', onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const _DataIntelligencePage()))),
          if (role == 'owner') _ModuleTile(Icons.fact_check_outlined, 'Fila de validação', 'Revisar compras recebidas antes de incluí-las na inteligência comercial.', onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const _PurchaseReviewPage()))),
          _ModuleTile(Icons.people_alt_outlined, 'Usuários', 'Contas consumidoras após o lançamento.', onTap: () => _openModule(context, 'Usuários', Icons.people_alt_outlined)),
          _ModuleTile(Icons.price_check_rounded, 'Catálogo e preços', 'Produtos, lojas e observações de preços.', onTap: () => _openModule(context, 'Catálogo e preços', Icons.price_check_rounded)),
          if (role == 'owner') _ModuleTile(Icons.store_mall_directory_outlined, 'Supermercados e cobertura', 'Cadastro, localização e verificação das lojas participantes.', onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const _StoresPage()))),
          _ModuleTile(Icons.assessment_outlined, 'Relatórios', 'Indicadores financeiros e inteligência comercial em PDF.', onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const _ReportsPage()))),
          _ModuleTile(Icons.history_rounded, 'Histórico de compras', 'Registros recebidos, filtros por período e situação.', onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const _PurchaseHistoryPage()))),
          _ModuleTile(Icons.account_balance_wallet_outlined, 'Financeiro administrativo', 'Controle interno da operação.', onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const _FinanceHistoryPage()))),
          _ModuleTile(Icons.storefront_outlined, 'Parceiros comerciais', 'Prospecção, contatos e relacionamento comercial.', onTap: () => _openModule(context, 'Parceiros comerciais', Icons.storefront_outlined)),
          if (role == 'owner') _ModuleTile(Icons.groups_2_outlined, 'Equipe e permissões', 'Convites e gestão de acessos administrativos.', onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const _TeamPage()))),
          _ModuleTile(Icons.security_outlined, 'Auditoria e segurança', 'Histórico e controles de segurança.', onTap: () => _openModule(context, 'Auditoria e segurança', Icons.security_outlined)),
          if (role == 'owner') _ModuleTile(Icons.auto_awesome, 'JustPay Copilot', 'Assistente de gestão, estatísticas e crescimento.', featured: true, onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const _CopilotPage()))),
          const SizedBox(height: 12),
          const Text('Os módulos exibem a estrutura inicial. Dados e operações serão liberados conforme a implementação e as permissões do banco.', style: TextStyle(color: Colors.black54, height: 1.4, fontSize: 12)),
        ]),
      );
    },
  );
}

void _openModule(BuildContext context, String title, IconData icon) {
  Navigator.push(context, MaterialPageRoute(builder: (_) => _ModulePage(title: title, icon: icon)));
}

class _ModuleTile extends StatelessWidget {
  final IconData icon;
  final String title;
  final String subtitle;
  final VoidCallback onTap;
  final bool featured;
  const _ModuleTile(this.icon, this.title, this.subtitle, {required this.onTap, this.featured = false});

  @override
  Widget build(BuildContext context) => Card(
    elevation: 0, color: Colors.white, margin: const EdgeInsets.only(bottom: 10),
    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(17), side: const BorderSide(color: Color(0xFFE5ECEF))),
    child: ListTile(
      onTap: onTap,
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 5),
      leading: CircleAvatar(backgroundColor: featured ? _navy : const Color(0xFFE4F5EF), child: Icon(icon, color: featured ? _mint : _blue)),
      title: Text(title, style: const TextStyle(fontWeight: FontWeight.w800, color: _navy)),
      subtitle: Text(subtitle, style: const TextStyle(fontSize: 11)),
      trailing: const Icon(Icons.chevron_right_rounded, color: Colors.black38),
    ),
  );
}


class _MetricsPage extends StatefulWidget {
  const _MetricsPage({super.key});
  @override
  State<_MetricsPage> createState() => _MetricsPageState();
}

class _MetricsPageState extends State<_MetricsPage> {
  late Future<List<dynamic>> _future;

  @override
  void initState() {
    super.initState();
    _future = _loadMetrics();
  }

  Future<List<dynamic>> _loadMetrics() async {
    final session = Supabase.instance.client.auth.currentSession;
    if (session == null) throw Exception('Sua sessão expirou. Entre novamente.');
    final response = await http.get(
      Uri.parse('$_apiBaseUrl/api/manager/metrics'),
      headers: {'Authorization': 'Bearer ${session.accessToken}'},
    ).timeout(const Duration(seconds: 15));
    final data = jsonDecode(response.body);
    if (response.statusCode < 200 || response.statusCode >= 300) {
      final detail = data is Map ? (data['detail'] ?? 'Não foi possível carregar os indicadores.') : 'Não foi possível carregar os indicadores.';
      throw Exception(detail.toString());
    }
    if (data is! Map || data['metrics'] is! List) throw Exception('Resposta inválida dos indicadores.');
    return data['metrics'] as List<dynamic>;
  }

  String _formatValue(dynamic value, String unit) {
    final number = double.tryParse(value.toString());
    if (number == null) return value.toString();
    final formatted = number == number.roundToDouble()
        ? number.toStringAsFixed(0)
        : number.toStringAsFixed(2);
    if (unit == 'brl') return 'R\$ $formatted';
    if (unit == 'percent') return '$formatted%';
    return unit == 'count' ? formatted : '$formatted $unit';
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('Visão geral', style: TextStyle(fontWeight: FontWeight.w800)),
      actions: [IconButton(
        tooltip: 'Atualizar indicadores',
        onPressed: () => setState(() => _future = _loadMetrics()),
        icon: const Icon(Icons.refresh_rounded),
      )],
    ),
    body: FutureBuilder<List<dynamic>>(
      future: _future,
      builder: (context, snapshot) {
        if (snapshot.connectionState != ConnectionState.done) {
          return const Center(child: CircularProgressIndicator());
        }
        if (snapshot.hasError) {
          return Center(child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(mainAxisSize: MainAxisSize.min, children: [
              const Icon(Icons.cloud_off_rounded, size: 42, color: _blue),
              const SizedBox(height: 12),
              const Text('Não foi possível carregar os indicadores.', style: TextStyle(fontWeight: FontWeight.w800, color: _navy)),
              const SizedBox(height: 8),
              Text(snapshot.error.toString(), textAlign: TextAlign.center),
              const SizedBox(height: 14),
              FilledButton(onPressed: () => setState(() => _future = _loadMetrics()), child: const Text('Tentar novamente')),
            ]),
          ));
        }
        final metrics = snapshot.data ?? [];
        if (metrics.isEmpty) {
          return ListView(padding: const EdgeInsets.all(22), children: const [
            Card(elevation: 0, child: Padding(
              padding: EdgeInsets.all(22),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Icon(Icons.insights_rounded, size: 38, color: _blue),
                SizedBox(height: 14),
                Text('Painel conectado', style: TextStyle(fontSize: 21, fontWeight: FontWeight.w800, color: _navy)),
                SizedBox(height: 8),
                Text('Ainda não há indicadores registrados. Como o JustPay está em pré-lançamento, vamos começar acompanhando infraestrutura, segurança, custos e testes. Nenhum número comercial será estimado como se fosse resultado real.'),
              ]),
            )),
          ]);
        }
        return ListView(padding: const EdgeInsets.all(16), children: [
          const Text('Indicadores registrados', style: TextStyle(fontSize: 20, fontWeight: FontWeight.w800, color: _navy)),
          const SizedBox(height: 5),
          Text('${metrics.length} registros · dados protegidos do Manager', style: const TextStyle(color: Colors.black54)),
          const SizedBox(height: 12),
          ...metrics.map((item) {
            final metric = item as Map;
            final status = (metric['status'] ?? 'observed').toString();
            final statusLabel = status == 'observed' ? 'Observado' : status == 'estimated' ? 'Estimativa' : 'Meta';
            return Card(
              elevation: 0,
              margin: const EdgeInsets.only(bottom: 10),
              child: ListTile(
                title: Text((metric['metric_label'] ?? metric['metric_key'] ?? 'Indicador').toString(), style: const TextStyle(fontWeight: FontWeight.w800)),
                subtitle: Text('${metric['period_start'] ?? 'Sem início'} a ${metric['period_end'] ?? 'Sem fim'} · $statusLabel\nFonte: ${metric['source'] ?? 'Não informada'}'),
                isThreeLine: true,
                trailing: Text(_formatValue(metric['metric_value'], (metric['unit'] ?? 'count').toString()), style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w800, color: _blue)),
              ),
            );
          }),
        ]);
      },
    ),
  );
}



class _PurchaseHistoryPage extends StatefulWidget {
  const _PurchaseHistoryPage({super.key});
  @override State<_PurchaseHistoryPage> createState() => _PurchaseHistoryPageState();
}
class _PurchaseHistoryPageState extends State<_PurchaseHistoryPage> {
  int days = 30; String status = 'all'; bool loading = true; String? error;
  List<Map<String, dynamic>> events = [];
  @override void initState() { super.initState(); load(); }
  Future<void> load() async {
    setState(() { loading = true; error = null; });
    try {
      final session = Supabase.instance.client.auth.currentSession;
      if (session == null) throw Exception('Sessão expirada.');
      final uri = Uri.parse('$_apiBaseUrl/api/manager/purchases/history').replace(queryParameters: {'period_days': days.toString(), 'status': status, 'limit': '200'});
      final response = await http.get(uri, headers: {'Authorization': 'Bearer ' + session.accessToken}).timeout(const Duration(seconds: 20));
      final data = jsonDecode(response.body);
      if (response.statusCode < 200 || response.statusCode >= 300) throw Exception(data is Map ? (data['detail'] ?? 'Falha ao carregar histórico.') : 'Falha ao carregar histórico.');
      if (data is! Map || data['events'] is! List) throw Exception('Resposta inválida.');
      if (mounted) setState(() => events = (data['events'] as List).map((e) => Map<String, dynamic>.from(e as Map)).toList());
    } catch (e) { if (mounted) setState(() => error = e.toString()); }
    finally { if (mounted) setState(() => loading = false); }
  }
  String money(dynamic v) => 'R\$ ' + ((double.tryParse((v ?? 0).toString()) ?? 0).toStringAsFixed(2));
  @override Widget build(BuildContext context) {
    final validated = events.where((e) => e['validation_status'] == 'validated').length;
    final pending = events.where((e) => e['validation_status'] == 'pending' || e['validation_status'] == 'needs_review').length;
    final sum = events.fold<double>(0, (a, e) => a + (double.tryParse((e['total_amount'] ?? 0).toString()) ?? 0));
    return Scaffold(appBar: AppBar(title: const Text('Histórico de compras'), actions: [IconButton(onPressed: load, icon: const Icon(Icons.refresh))]),
      body: loading ? const Center(child: CircularProgressIndicator()) : error != null ? Center(child: Padding(padding: const EdgeInsets.all(20), child: Column(mainAxisSize: MainAxisSize.min, children: [Text(error!), FilledButton(onPressed: load, child: const Text('Tentar novamente'))]))) :
      ListView(padding: const EdgeInsets.all(14), children: [
        Row(children: [Expanded(child: DropdownButtonFormField<int>(value: days, decoration: const InputDecoration(labelText: 'Período'), items: const [DropdownMenuItem(value: 7, child: Text('7 dias')), DropdownMenuItem(value: 30, child: Text('30 dias')), DropdownMenuItem(value: 90, child: Text('90 dias')), DropdownMenuItem(value: 365, child: Text('12 meses'))], onChanged: (v) { if (v != null) setState(() { days = v; load(); }); })),
        const SizedBox(width: 8), Expanded(child: DropdownButtonFormField<String>(value: status, decoration: const InputDecoration(labelText: 'Situação'), items: const [DropdownMenuItem(value: 'all', child: Text('Todas')), DropdownMenuItem(value: 'validated', child: Text('Validadas')), DropdownMenuItem(value: 'pending', child: Text('Pendentes')), DropdownMenuItem(value: 'rejected', child: Text('Rejeitadas'))], onChanged: (v) { if (v != null) setState(() { status = v; load(); }); }))]),
        Card(elevation: 0, child: Padding(padding: const EdgeInsets.all(15), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Text('Resumo do período', style: TextStyle(fontWeight: FontWeight.w800, color: _navy)), const SizedBox(height: 10),
          Text('Registros: ' + events.length.toString() + ' · Validados: ' + validated.toString() + ' · Pendentes: ' + pending.toString()),
          const SizedBox(height: 8), Text('Soma informativa dos registros: ' + money(sum), style: const TextStyle(fontWeight: FontWeight.w800, color: _blue)),
          const Text('Não representa faturamento auditado. Limite: 200 registros.', style: TextStyle(fontSize: 10, color: Colors.black54)),
        ]))),
        if (events.isEmpty) const Card(elevation: 0, child: Padding(padding: EdgeInsets.all(20), child: Text('Nenhuma compra registrada neste período.'))),
        ...events.map((e) { final store = Map<String, dynamic>.from((e['store'] as Map?) ?? const {}); final items = (e['items'] as List?) ?? const [];
          return Card(elevation: 0, child: ExpansionTile(title: Text((store['name'] ?? 'Supermercado').toString()), subtitle: Text((e['occurred_at'] ?? '').toString() + ' · ' + (e['validation_status'] ?? '').toString()), trailing: Text(money(e['total_amount'])), children: [
            for (final raw in items) ListTile(dense: true, title: Text((raw as Map)['product_name'].toString()), subtitle: Text('Quantidade: ' + (raw['quantity'] ?? '').toString()), trailing: Text(money(raw['line_total']))),
          ]));
        }),
      ]));
  }
}
class _PurchaseReviewPage extends StatefulWidget {
  const _PurchaseReviewPage({super.key});
  @override
  State<_PurchaseReviewPage> createState() => _PurchaseReviewPageState();
}

class _PurchaseReviewPageState extends State<_PurchaseReviewPage> {
  late Future<List<dynamic>> _future;

  @override
  void initState() {
    super.initState();
    _future = _load();
  }

  Future<List<dynamic>> _load() async {
    final session = Supabase.instance.client.auth.currentSession;
    if (session == null) throw Exception('Sua sessão expirou. Entre novamente.');
    final response = await http.get(
      Uri.parse('$_apiBaseUrl/api/manager/purchases/review-queue'),
      headers: {'Authorization': 'Bearer ${session.accessToken}'},
    ).timeout(const Duration(seconds: 20));
    final data = jsonDecode(response.body);
    if (response.statusCode < 200 || response.statusCode >= 300) {
      final detail = data is Map ? (data['detail'] ?? 'Não foi possível carregar a fila.') : 'Não foi possível carregar a fila.';
      throw Exception(detail.toString());
    }
    if (data is! Map || data['events'] is! List) throw Exception('Resposta inválida da fila de validação.');
    return data['events'] as List<dynamic>;
  }

  Future<void> _review(String eventId, String status) async {
    final session = Supabase.instance.client.auth.currentSession;
    if (session == null) return;
    try {
      final response = await http.patch(
        Uri.parse('$_apiBaseUrl/api/manager/purchases/$eventId/review'),
        headers: {
          'Authorization': 'Bearer ${session.accessToken}',
          'Content-Type': 'application/json',
        },
        body: jsonEncode({
          'validation_status': status,
          'review_note': status == 'validated' ? 'Validado pelo Manager.' : 'Rejeitado pelo Manager.',
        }),
      ).timeout(const Duration(seconds: 20));
      final data = jsonDecode(response.body);
      if (response.statusCode < 200 || response.statusCode >= 300) {
        final detail = data is Map ? (data['detail'] ?? 'Não foi possível atualizar a compra.') : 'Não foi possível atualizar a compra.';
        throw Exception(detail.toString());
      }
      if (!mounted) return;
      setState(() => _future = _load());
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(
        content: Text(status == 'validated' ? 'Compra validada.' : 'Compra rejeitada.'),
      ));
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error.toString())));
    }
  }

  String _money(dynamic value) {
    final number = double.tryParse((value ?? 0).toString()) ?? 0;
    return 'R\$ ${number.toStringAsFixed(2)}';
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('Fila de validação', style: TextStyle(fontWeight: FontWeight.w800)),
      actions: [IconButton(tooltip: 'Atualizar', onPressed: () => setState(() => _future = _load()), icon: const Icon(Icons.refresh_rounded))],
    ),
    body: FutureBuilder<List<dynamic>>(
      future: _future,
      builder: (context, snapshot) {
        if (snapshot.connectionState != ConnectionState.done) return const Center(child: CircularProgressIndicator());
        if (snapshot.hasError) return Center(child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            const Icon(Icons.cloud_off_rounded, size: 42, color: _blue),
            const SizedBox(height: 12),
            const Text('Não foi possível carregar as compras.', style: TextStyle(fontWeight: FontWeight.w800, color: _navy)),
            const SizedBox(height: 8),
            Text(snapshot.error.toString(), textAlign: TextAlign.center),
            const SizedBox(height: 14),
            FilledButton(onPressed: () => setState(() => _future = _load()), child: const Text('Tentar novamente')),
          ]),
        ));
        final events = snapshot.data ?? [];
        if (events.isEmpty) return const Center(child: Padding(
          padding: EdgeInsets.all(28),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            Icon(Icons.inbox_outlined, size: 48, color: _blue),
            SizedBox(height: 12),
            Text('Fila vazia', style: TextStyle(fontSize: 21, fontWeight: FontWeight.w800, color: _navy)),
            SizedBox(height: 6),
            Text('Quando o JustPay AI enviar compras, os registros pendentes aparecerão aqui para revisão.', textAlign: TextAlign.center),
          ]),
        ));
        return ListView(padding: const EdgeInsets.all(14), children: [
          Text('${events.length} compras aguardando análise', style: const TextStyle(color: Colors.black54)),
          const SizedBox(height: 8),
          ...events.map((raw) {
            final event = Map<String, dynamic>.from(raw as Map);
            final store = Map<String, dynamic>.from((event['store'] as Map?) ?? const {});
            final items = (event['items'] as List?) ?? const [];
            final eventId = (event['event_id'] ?? '').toString();
            final itemWidgets = items.map((rawItem) {
              final item = Map<String, dynamic>.from(rawItem as Map);
              return Padding(
                padding: const EdgeInsets.only(top: 7),
                child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Expanded(child: Text('${item['product_name'] ?? 'Produto'} · ${item['quantity'] ?? 1} ${item['unit'] ?? 'un'}', style: const TextStyle(fontSize: 13))),
                  Text(_money(item['line_total']), style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700)),
                ]),
              );
            }).toList();
            return Card(
              elevation: 0,
              margin: const EdgeInsets.only(bottom: 12),
              child: Padding(
                padding: const EdgeInsets.all(15),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text((store['name'] ?? 'Supermercado não identificado').toString(), style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w800, color: _navy)),
                  Text('${store['city'] ?? ''} · ${store['state'] ?? ''}', style: const TextStyle(color: Colors.black54, fontSize: 12)),
                  const SizedBox(height: 7),
                  Text('Origem: ${event['source'] ?? 'não informada'} · ${event['occurred_at'] ?? 'data não informada'}', style: const TextStyle(fontSize: 11, color: Colors.black54)),
                  const Divider(height: 18),
                  ...itemWidgets,
                  const Divider(height: 18),
                  Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
                    const Text('Total informado', style: TextStyle(fontWeight: FontWeight.w700)),
                    Text(_money(event['total_amount']), style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w900, color: _blue)),
                  ]),
                  const SizedBox(height: 12),
                  Row(children: [
                    Expanded(child: OutlinedButton(
                      onPressed: eventId.isEmpty ? null : () => _review(eventId, 'rejected'),
                      child: const Text('Rejeitar'),
                    )),
                    const SizedBox(width: 10),
                    Expanded(child: FilledButton(
                      onPressed: eventId.isEmpty ? null : () => _review(eventId, 'validated'),
                      child: const Text('Validar compra'),
                    )),
                  ]),
                ]),
              ),
            );
          }),
        ]);
      },
    ),
  );
}

class _DataIntelligencePage extends StatefulWidget {
  const _DataIntelligencePage({super.key});
  @override
  State<_DataIntelligencePage> createState() => _DataIntelligencePageState();
}

class _DataIntelligencePageState extends State<_DataIntelligencePage> {
  late Future<Map<String, dynamic>> _future;

  @override
  void initState() {
    super.initState();
    _future = _load();
  }

  Future<Map<String, dynamic>> _load() async {
    final session = Supabase.instance.client.auth.currentSession;
    if (session == null) throw Exception('Sua sessão expirou. Entre novamente.');
    final headers = {'Authorization': 'Bearer ${session.accessToken}'};
    final responses = await Future.wait([
      http.get(Uri.parse('$_apiBaseUrl/api/manager/overview'), headers: headers).timeout(const Duration(seconds: 20)),
      http.get(Uri.parse('$_apiBaseUrl/api/manager/intelligence'), headers: headers).timeout(const Duration(seconds: 20)),
    ]);
    final decodedOverview = jsonDecode(responses[0].body);
    final decodedIntelligence = jsonDecode(responses[1].body);
    for (final response in responses) {
      if (response.statusCode < 200 || response.statusCode >= 300) {
        final decoded = jsonDecode(response.body);
        final detail = decoded is Map ? (decoded['detail'] ?? 'Não foi possível carregar os dados.') : 'Não foi possível carregar os dados.';
        throw Exception(detail.toString());
      }
    }
    if (decodedOverview is! Map || decodedIntelligence is! Map) throw Exception('Resposta inválida da central de dados.');
    return {'overview': Map<String, dynamic>.from(decodedOverview), 'intelligence': Map<String, dynamic>.from(decodedIntelligence)};
  }

  int _count(Map<String, dynamic> data, String key) => int.tryParse((data[key] ?? 0).toString()) ?? 0;

  Widget _metric(String label, String value, IconData icon, {Color color = _blue}) => Card(
    elevation: 0,
    color: Colors.white,
    child: Padding(
      padding: const EdgeInsets.all(15),
      child: Row(children: [
        CircleAvatar(backgroundColor: color.withOpacity(.10), child: Icon(icon, color: color)),
        const SizedBox(width: 12),
        Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(label, style: const TextStyle(color: Colors.black54, fontSize: 12)),
          const SizedBox(height: 3),
          Text(value, style: const TextStyle(color: _navy, fontSize: 22, fontWeight: FontWeight.w800)),
        ])),
      ]),
    ),
  );

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('Central de dados', style: TextStyle(fontWeight: FontWeight.w800)),
      actions: [IconButton(tooltip: 'Atualizar', onPressed: () => setState(() => _future = _load()), icon: const Icon(Icons.refresh_rounded))],
    ),
    body: FutureBuilder<Map<String, dynamic>>(
      future: _future,
      builder: (context, snapshot) {
        if (snapshot.connectionState != ConnectionState.done) return const Center(child: CircularProgressIndicator());
        if (snapshot.hasError) return Center(child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            const Icon(Icons.cloud_off_rounded, size: 42, color: _blue),
            const SizedBox(height: 12),
            const Text('Não foi possível carregar a central de dados.', style: TextStyle(fontWeight: FontWeight.w800, color: _navy)),
            const SizedBox(height: 8),
            Text(snapshot.error.toString(), textAlign: TextAlign.center),
            const SizedBox(height: 14),
            FilledButton(onPressed: () => setState(() => _future = _load()), child: const Text('Tentar novamente')),
          ]),
        ));
        final data = snapshot.data!;
        final overview = data['overview'] as Map<String, dynamic>;
        final intelligence = data['intelligence'] as Map<String, dynamic>;
        final stores = (intelligence['stores'] as List?) ?? const [];
        final products = (intelligence['products'] as List?) ?? const [];
        final status = (intelligence['data_status'] ?? 'empty').toString();
        final minUsers = _count(intelligence, 'minimum_distinct_users');
        return ListView(padding: const EdgeInsets.all(16), children: [
          Container(
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(gradient: const LinearGradient(colors: [_navy, _blue]), borderRadius: BorderRadius.circular(22)),
            child: const Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text('FLUXO DE DADOS DO JUSTPAY AI', style: TextStyle(color: _mint, fontSize: 10, letterSpacing: 1.4, fontWeight: FontWeight.w900)),
              SizedBox(height: 8),
              Text('Operação e inteligência de consumo', style: TextStyle(color: Colors.white, fontSize: 22, fontWeight: FontWeight.w800)),
              SizedBox(height: 6),
              Text('Acompanhe contas consumidoras, eventos de compra, validação e indicadores comerciais agregados.', style: TextStyle(color: Colors.white70, height: 1.4)),
            ]),
          ),
          const SizedBox(height: 14),
          _metric('Contas consumidoras cadastradas', _count(overview, 'consumer_accounts').toString(), Icons.people_alt_outlined),
          _metric('Com consentimento para análise agregada', _count(overview, 'consenting_consumers').toString(), Icons.verified_user_outlined),
          _metric('Eventos de compra recebidos', _count(overview, 'purchase_events_total').toString(), Icons.shopping_bag_outlined),
          _metric('Aguardando validação/revisão', _count(overview, 'purchase_events_pending').toString(), Icons.pending_actions_outlined, color: Colors.orange.shade800),
          _metric('Compras validadas', _count(overview, 'purchase_events_validated').toString(), Icons.fact_check_outlined, color: Colors.green.shade700),
          _metric('Itens de compra armazenados', _count(overview, 'purchase_items_total').toString(), Icons.inventory_2_outlined),
          _metric('Supermercados verificados', _count(overview, 'stores_verified').toString(), Icons.storefront_outlined),
          _metric('Produtos ativos no catálogo', _count(overview, 'catalog_products').toString(), Icons.qr_code_2_outlined),
          const SizedBox(height: 16),
          const Text('Inteligência comercial', style: TextStyle(fontSize: 19, fontWeight: FontWeight.w800, color: _navy)),
          const SizedBox(height: 5),
          Text('Compras validadas analisadas: ${_count(intelligence, 'events_analyzed')} · grupo mínimo: $minUsers consumidores', style: const TextStyle(color: Colors.black54)),
          const SizedBox(height: 10),
          if (status == 'empty' || (stores.isEmpty && products.isEmpty))
            Card(elevation: 0, child: Padding(
              padding: const EdgeInsets.all(18),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                const Icon(Icons.insights_outlined, size: 34, color: _blue),
                const SizedBox(height: 10),
                const Text('Ainda não há grupos comerciais disponíveis', style: TextStyle(fontWeight: FontWeight.w800, color: _navy)),
                const SizedBox(height: 6),
                Text(status == 'suppressed'
                  ? 'Existem registros, mas os grupos ainda não atingem o mínimo de consumidores distintos. Nenhum resultado individual é exibido.'
                  : 'Quando o JustPay AI enviar compras consentidas e validadas, os comparativos por supermercado, produto e preço aparecerão aqui.'),
              ]),
            ))
          else ...[
            ...stores.map((raw) {
              final item = Map<String, dynamic>.from(raw as Map);
              return Card(elevation: 0, child: ListTile(
                leading: const Icon(Icons.store_mall_directory_outlined, color: _blue),
                title: Text((item['store_name'] ?? 'Supermercado').toString(), style: const TextStyle(fontWeight: FontWeight.w800)),
                subtitle: Text('${item['city'] ?? ''} · ${item['state'] ?? ''}\\n${item['validated_purchase_events'] ?? 0} compras validadas · ${item['distinct_users'] ?? 0} consumidores'),
                isThreeLine: true,
              ));
            }),
            ...products.map((raw) {
              final item = Map<String, dynamic>.from(raw as Map);
              return Card(elevation: 0, child: ListTile(
                leading: const Icon(Icons.qr_code_2_outlined, color: _blue),
                title: Text((item['product_name'] ?? 'Produto').toString(), style: const TextStyle(fontWeight: FontWeight.w800)),
                subtitle: Text('${item['category'] ?? 'Geral'} · ${item['store_name'] ?? 'Supermercado'}'),
                trailing: Text('R\$ ${item['average_unit_price_brl'] ?? '—'}', style: const TextStyle(fontWeight: FontWeight.w800, color: _blue)),
              ));
            }),
          ],
          const SizedBox(height: 12),
          Text('Atualização dos dados: ${overview['data_as_of'] ?? 'não informada'} · resultados comerciais agregados; grupos abaixo do limite são suprimidos.', style: const TextStyle(fontSize: 11, color: Colors.black54)),
        ]);
      },
    ),
  );
}

class _ModulePage extends StatefulWidget {
  final String title; final IconData icon;
  const _ModulePage({required this.title, required this.icon});
  @override State<_ModulePage> createState() => _ModulePageState();
}

class _ModulePageState extends State<_ModulePage> {
  bool loading = true; String? error; List<Map<String,dynamic>> rows = [];
  String get table => widget.title == 'Financeiro' ? 'manager_financial_entries' : widget.title == 'Catálogo e preços' ? 'manager_catalog_items' : widget.title == 'Relatórios' ? 'manager_financial_entries' : widget.title == 'Auditoria e segurança' ? 'manager_audit_logs' : 'manager_store_partners';
  bool get finance => widget.title == 'Financeiro';
  bool get reports => widget.title == 'Relatórios';
  bool get audit => widget.title == 'Auditoria e segurança';
  bool get partners => widget.title == 'Parceiros comerciais';
  bool get unsupported => widget.title == 'Usuários' || widget.title == 'Equipe e permissões';
  @override void initState(){ super.initState(); if(!unsupported) load(); else loading=false; }
  Future<void> load() async {
    setState((){loading=true;error=null;});
    try { final data=await Supabase.instance.client.from(table).select().order('created_at',ascending:false).limit(100);
      if(mounted) setState(()=>rows=(data as List).map((e)=>Map<String,dynamic>.from(e as Map)).toList());
    } catch(e){ if(mounted) setState(()=>error=e.toString()); }
    finally { if(mounted) setState(()=>loading=false); }
  }
  double sum(String kind)=>rows.where((r)=>r['entry_type']==kind).fold<double>(0,(v,r)=>v+((r['amount'] as num?)?.toDouble()??0));
  Future<void> addRecord() async {
    final keys=finance?['entry_type','category','description','amount','occurred_on']:partners?['name','contact_name','email','phone','city','state','status','notes']:['name','category','unit','reference_price','sku','notes'];
    final ctrls={for(final k in keys) k:TextEditingController()};
    if(finance){ctrls['entry_type']!.text='expense';ctrls['category']!.text='Operacional';ctrls['occurred_on']!.text=DateTime.now().toIso8601String().substring(0,10);} else if(partners){ctrls['status']!.text='prospect';} else {ctrls['unit']!.text='un';ctrls['category']!.text='Geral';}
    final labels=finance?['Tipo income/expense','Categoria','Descrição','Valor R\$','Data AAAA-MM-DD']:partners?['Empresa','Pessoa de contato','E-mail','Telefone','Cidade','Estado','Status (prospect/active/inactive)','Observações']:['Nome','Categoria','Unidade','Preço R\$','SKU','Observações'];
    final ok=await showDialog<bool>(context:context,builder:(ctx)=>AlertDialog(title:Text(finance?'Novo lançamento':partners?'Novo parceiro comercial':'Novo produto'),content:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,children:[for(var i=0;i<keys.length;i++) Padding(padding:const EdgeInsets.only(bottom:8),child:TextField(controller:ctrls[keys[i]],decoration:InputDecoration(labelText:labels[i])))])),actions:[TextButton(onPressed:()=>Navigator.pop(ctx,false),child:const Text('Cancelar')),FilledButton(onPressed:()=>Navigator.pop(ctx,true),child:const Text('Salvar'))]));
    if(ok!=true){for(final x in ctrls.values){x.dispose();}return;}
    final user=Supabase.instance.client.auth.currentUser; if(user==null)return;
    final payload=<String,dynamic>{'created_by':user.id};
    for(final k in keys){final v=ctrls[k]!.text.trim();if((k=='name'||k=='category'||k=='amount')&&v.isEmpty){ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content:Text('Preencha os campos obrigatórios.')));for(final x in ctrls.values){x.dispose();}return;}if(v.isEmpty)continue;if(k=='amount'||k=='reference_price'){final n=double.tryParse(v.replaceAll(',','.'));if(n==null||n<0||(k=='amount'&&n==0)){ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content:Text('Valor inválido.')));for(final x in ctrls.values){x.dispose();}return;}payload[k]=n;}else{payload[k]=v;}}
    if(!finance&&!partners)payload['status']='active';
    try{final inserted=await Supabase.instance.client.from(table).insert(payload).select('id').single();await Supabase.instance.client.from('manager_audit_logs').insert({'actor_id':user.id,'action':'create','module':widget.title,'record_id':inserted['id'].toString(),'summary':finance?'Lançamento financeiro criado':partners?'Parceiro comercial cadastrado':'Produto cadastrado'});await load();}
    catch(e){if(mounted)ScaffoldMessenger.of(context).showSnackBar(SnackBar(content:Text('Falha ao salvar: '+e.toString())));} finally{for(final x in ctrls.values){x.dispose();}}
  }
  Widget summary(String label,double value)=>Card(elevation:0,child:Padding(padding:const EdgeInsets.all(14),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[Text(label,style:const TextStyle(fontSize:12,color:Colors.black54)),const SizedBox(height:5),Text('R\$ '+value.toStringAsFixed(2),style:const TextStyle(fontSize:17,fontWeight:FontWeight.w800,color:_navy))])));
  @override Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:Text(widget.title),actions:[IconButton(onPressed:load,icon:const Icon(Icons.refresh))]),floatingActionButton:(finance||widget.title=='Catálogo e preços'||partners)?FloatingActionButton.extended(onPressed:addRecord,icon:const Icon(Icons.add),label:Text(partners?'Novo parceiro':'Adicionar')):null,body:loading?const Center(child:CircularProgressIndicator()):error!=null?Center(child:Padding(padding:const EdgeInsets.all(22),child:Column(mainAxisSize:MainAxisSize.min,children:[const Text('Não foi possível carregar. Verifique a migração e as permissões.'),Text(error!,style:const TextStyle(fontSize:10)),FilledButton(onPressed:load,child:const Text('Tentar novamente'))]))):unsupported?const Center(child:Padding(padding:EdgeInsets.all(24),child:Text('A gestão de usuários e permissões será ativada numa etapa própria, com convites e controles de acesso seguros.',textAlign:TextAlign.center))):audit?(rows.isEmpty?const Center(child:Text('Nenhuma ação registrada.')):ListView(children:[for(final r in rows)ListTile(leading:const Icon(Icons.history),title:Text((r['action']??'').toString()+' · '+(r['module']??'').toString()),subtitle:Text((r['summary']??'').toString()+'\n'+(r['created_at']??'').toString()))])):reports?ListView(padding:const EdgeInsets.all(16),children:[const Text('Resumo financeiro registrado',style:TextStyle(fontSize:20,fontWeight:FontWeight.w800)),summary('Receitas registradas',sum('income')),summary('Despesas registradas',sum('expense')),summary('Saldo dos registros carregados',sum('income')-sum('expense')),Text(rows.length.toString()+' lançamentos. Valores calculados sobre até 100 registros; não representam faturamento conciliado.')]):rows.isEmpty?Center(child:Text(finance?'Nenhum lançamento. Use Adicionar.':partners?'Nenhum parceiro cadastrado. Use Novo parceiro.':'Catálogo vazio. Use Adicionar para cadastrar produtos.')):ListView(padding:const EdgeInsets.fromLTRB(12,12,12,90),children:[if(finance)Row(children:[Expanded(child:summary('Receitas',sum('income'))),Expanded(child:summary('Despesas',sum('expense')))]),for(final r in rows)Card(elevation:0,child:ListTile(leading:Icon(finance?Icons.account_balance_wallet:Icons.inventory_2,color:_blue),title:Text(finance?(r['description']??r['category']).toString():(r['name']??'').toString()),subtitle:Text(finance?(r['category']??'').toString()+' · '+(r['occurred_on']??'').toString():partners?((r['contact_name']??'').toString()+' · '+(r['city']??'').toString()+' / '+(r['state']??'').toString()+' · '+(r['status']??'').toString()):(r['category']??'').toString()+' · '+(r['unit']??'').toString()),trailing:Text(finance?'R\$ '+(r['amount'] as num).toStringAsFixed(2):(r['reference_price']==null?'—':'R\$ '+(r['reference_price'] as num).toStringAsFixed(2)))))]));
}
class _TeamPage extends StatefulWidget {
  const _TeamPage({super.key});
  @override
  State<_TeamPage> createState() => _TeamPageState();
}

class _TeamPageState extends State<_TeamPage> {
  bool _loading = true;
  bool _sending = false;
  String? _error;
  List<Map<String, dynamic>> _members = [];

  Future<Map<String, dynamic>> _request(String method, String path, {Map<String, dynamic>? body}) async {
    final session = Supabase.instance.client.auth.currentSession;
    if (session == null) throw Exception('Sua sessão expirou. Entre novamente.');
    final uri = Uri.parse('$_apiBaseUrl$path');
    final headers = <String, String>{'Authorization': 'Bearer ${session.accessToken}', 'Content-Type': 'application/json'};
    final response = method == 'GET'
        ? await http.get(uri, headers: headers).timeout(const Duration(seconds: 20))
        : method == 'POST'
            ? await http.post(uri, headers: headers, body: jsonEncode(body)).timeout(const Duration(seconds: 25))
            : await http.patch(uri, headers: headers, body: jsonEncode(body)).timeout(const Duration(seconds: 20));
    dynamic data;
    try { data = jsonDecode(response.body); } catch (_) { data = <String, dynamic>{}; }
    if (response.statusCode < 200 || response.statusCode >= 300) {
      final detail = data is Map ? (data['detail'] ?? 'Não foi possível concluir a operação.') : 'Não foi possível concluir a operação.';
      throw Exception(detail.toString());
    }
    return data is Map<String, dynamic> ? data : <String, dynamic>{};
  }

  Future<void> _load() async {
    setState(() { _loading = true; _error = null; });
    try {
      final data = await _request('GET', '/api/manager/team');
      final items = data['members'];
      if (items is! List) throw Exception('Resposta inválida ao carregar a equipe.');
      if (mounted) setState(() => _members = items.whereType<Map>().map((e) => Map<String, dynamic>.from(e)).toList());
    } catch (e) {
      if (mounted) setState(() => _error = e.toString().replaceFirst('Exception: ', ''));
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _invite() async {
    final email = TextEditingController();
    final name = TextEditingController();
    final valid = await showDialog<bool>(context: context, builder: (ctx) => AlertDialog(
      title: const Text('Convidar membro'),
      content: SingleChildScrollView(child: Column(mainAxisSize: MainAxisSize.min, children: [
        TextField(controller: name, textCapitalization: TextCapitalization.words, decoration: const InputDecoration(labelText: 'Nome (opcional)')),
        const SizedBox(height: 10),
        TextField(controller: email, keyboardType: TextInputType.emailAddress, autocorrect: false, decoration: const InputDecoration(labelText: 'E-mail')),
        const SizedBox(height: 10),
        const Text('O convite será enviado por e-mail. O novo acesso terá perfil de equipe, sem privilégios de proprietário.', style: TextStyle(fontSize: 12, color: Colors.black54)),
      ])),
      actions: [
        TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancelar')),
        FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Enviar convite')),
      ],
    ));
    final inviteEmail = email.text.trim();
    final inviteName = name.text.trim();
    email.dispose();
    name.dispose();
    if (valid != true) return;
    if (!inviteEmail.contains('@') || inviteEmail.length < 5) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Informe um e-mail válido.')));
      return;
    }
    setState(() => _sending = true);
    try {
      final result = await _request('POST', '/api/manager/team/invite', body: {'email': inviteEmail, 'name': inviteName});
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Convite enviado para ${result['email'] ?? inviteEmail}.')));
        await _load();
      }
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Falha no convite: ${e.toString().replaceFirst('Exception: ', '')}')));
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }

  Future<void> _setActive(Map<String, dynamic> member, bool active) async {
    final id = (member['auth_user_id'] ?? '').toString();
    if (id.isEmpty) return;
    try {
      await _request('PATCH', '/api/manager/team/$id', body: {'active': active});
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(active ? 'Acesso ativado.' : 'Acesso desativado.')));
        await _load();
      }
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Não foi possível alterar o acesso: ${e.toString().replaceFirst('Exception: ', '')}')));
    }
  }

  String _date(dynamic value) {
    final parsed = DateTime.tryParse((value ?? '').toString());
    if (parsed == null) return 'Data não disponível';
    final local = parsed.toLocal();
    return '${local.day.toString().padLeft(2, '0')}/${local.month.toString().padLeft(2, '0')}/${local.year}';
  }

  @override
  void initState() { super.initState(); _load(); }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Equipe e permissões', style: TextStyle(fontWeight: FontWeight.w800)),
      actions: [IconButton(tooltip: 'Atualizar equipe', onPressed: _loading ? null : _load, icon: const Icon(Icons.refresh_rounded))]),
    floatingActionButton: FloatingActionButton.extended(onPressed: (_sending || _loading) ? null : _invite, icon: const Icon(Icons.person_add_alt_1), label: Text(_sending ? 'Enviando...' : 'Convidar membro')),
    body: _loading
      ? const Center(child: CircularProgressIndicator())
      : _error != null
        ? Center(child: Padding(padding: const EdgeInsets.all(24), child: Column(mainAxisSize: MainAxisSize.min, children: [
            const Icon(Icons.cloud_off_rounded, size: 42, color: _blue),
            const SizedBox(height: 12),
            const Text('Não foi possível carregar a equipe.', style: TextStyle(fontWeight: FontWeight.w800, color: _navy)),
            const SizedBox(height: 8),
            Text(_error!, textAlign: TextAlign.center),
            const SizedBox(height: 14),
            FilledButton(onPressed: _load, child: const Text('Tentar novamente')),
          ])))
        : _members.isEmpty
          ? const Center(child: Padding(padding: EdgeInsets.all(24), child: Text('Nenhum membro administrativo cadastrado.', textAlign: TextAlign.center)))
          : ListView(padding: const EdgeInsets.fromLTRB(12, 12, 12, 90), children: [
              Card(elevation: 0, child: Padding(padding: const EdgeInsets.all(16), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: const [
                Text('Acesso administrativo', style: TextStyle(fontWeight: FontWeight.w800, color: _navy)),
                SizedBox(height: 6),
                Text('Somente o proprietário pode gerenciar a equipe. Convites novos recebem acesso de equipe, nunca de proprietário.', style: TextStyle(fontSize: 12, color: Colors.black54)),
              ]))),
              const SizedBox(height: 8),
              for (final member in _members)
                Card(elevation: 0, margin: const EdgeInsets.only(bottom: 9), child: Padding(padding: const EdgeInsets.symmetric(vertical: 5), child: Column(children: [
                  ListTile(
                    leading: CircleAvatar(backgroundColor: const Color(0xFFE4F5EF), child: Icon(member['role'] == 'owner' ? Icons.verified_user_outlined : Icons.person_outline, color: _blue)),
                    title: Text((member['email'] ?? 'E-mail não disponível').toString(), style: const TextStyle(fontWeight: FontWeight.w800)),
                    subtitle: Text('${member['role'] == 'owner' ? 'Proprietário' : 'Equipe'} · ${member['active'] == true ? 'Ativo' : 'Inativo'}\nCriado em ${_date(member['created_at'])}'),
                    isThreeLine: true,
                  ),
                  if (member['role'] != 'owner')
                    SwitchListTile(
                      dense: true,
                      title: const Text('Acesso ativo', style: TextStyle(fontSize: 13)),
                      value: member['active'] == true,
                      onChanged: (value) => _setActive(member, value),
                    )
                  else
                    const Padding(padding: EdgeInsets.fromLTRB(16, 0, 16, 12), child: Align(alignment: Alignment.centerLeft, child: Text('Acesso protegido · não pode ser alterado nesta tela', style: TextStyle(fontSize: 11, color: Colors.black54)))),
                ]))),
            ]),
  );
}

class _CopilotPage extends StatefulWidget {
  const _CopilotPage();
  @override
  State<_CopilotPage> createState() => _CopilotPageState();
}

class _CopilotPageState extends State<_CopilotPage> {
  final _prompt = TextEditingController();
  final _scrollController = ScrollController();
  final List<Map<String, String>> _messages = [
    {'role': 'assistant', 'text': 'Sou o JustPay Copilot, seu assistente administrativo. Posso ajudar com gestão, operações, estatísticas, relatórios e planos de crescimento. Ainda estou em pré-lançamento e não inventarei indicadores que não estejam conectados.'}
  ];
  bool _busy = false;

  @override
  void dispose() {
    _prompt.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  void _scrollToLatest() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!_scrollController.hasClients) return;
      _scrollController.animateTo(
        _scrollController.position.maxScrollExtent,
        duration: const Duration(milliseconds: 220),
        curve: Curves.easeOut,
      );
    });
  }

  Future<void> _send() async {
    final value = _prompt.text.trim();
    if (value.isEmpty || _busy) return;
    final session = Supabase.instance.client.auth.currentSession;
    if (session == null) {
      setState(() => _messages.add({'role': 'error', 'text': 'Sua sessão expirou. Entre novamente no Manager.'}));
      return;
    }
    setState(() { _messages.add({'role': 'user', 'text': value}); _prompt.clear(); _busy = true; });
    _scrollToLatest();
    try {
      final response = await http.post(
        Uri.parse('$_apiBaseUrl/api/manager/copilot'),
        headers: {'Content-Type': 'application/json', 'Authorization': 'Bearer ${session.accessToken}'},
        body: jsonEncode({'message': value}),
      ).timeout(const Duration(seconds: 60));
      final data = jsonDecode(response.body);
      if (response.statusCode < 200 || response.statusCode >= 300) {
        final detail = data is Map ? (data['detail'] ?? 'Falha ao consultar o Copilot.') : 'Falha ao consultar o Copilot.';
        throw Exception(detail.toString());
      }
      if (data is! Map || data['answer'] is! String) throw Exception('Resposta inválida do serviço.');
      if (mounted) {
        setState(() => _messages.add({'role': 'assistant', 'text': data['answer'] as String}));
        _scrollToLatest();
      }
    } catch (e) {
      if (mounted) {
        setState(() => _messages.add({'role': 'error', 'text': 'Não consegui consultar o Copilot: ${e.toString().replaceFirst('Exception: ', '')}'}));
        _scrollToLatest();
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('JustPay Copilot', style: TextStyle(fontWeight: FontWeight.w800))),
    body: SafeArea(child: Center(child: ConstrainedBox(
      constraints: const BoxConstraints(maxWidth: 760),
      child: Column(children: [
        Container(width: double.infinity, margin: const EdgeInsets.fromLTRB(16, 12, 16, 8), padding: const EdgeInsets.all(18),
          decoration: BoxDecoration(gradient: const LinearGradient(colors: [_navy, _blue]), borderRadius: BorderRadius.circular(20)),
          child: const Row(children: [
            CircleAvatar(backgroundColor: Color(0xFF285B70), child: Icon(Icons.auto_awesome, color: _mint)),
            SizedBox(width: 12), Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text('Copiloto administrativo', style: TextStyle(color: Colors.white, fontWeight: FontWeight.w800, fontSize: 17)),
              SizedBox(height: 3), Text('Análise, estratégia e inteligência coletiva', style: TextStyle(color: Colors.white70, fontSize: 12)),
            ])),
          ]),
        ),
        Expanded(child: ListView(controller: _scrollController, padding: const EdgeInsets.all(16), children: _messages.map((m) {
          final isUser = m['role'] == 'user';
          final isError = m['role'] == 'error';
          return Align(alignment: isUser ? Alignment.centerRight : Alignment.centerLeft, child: Container(
            constraints: const BoxConstraints(maxWidth: 620), margin: const EdgeInsets.only(bottom: 10), padding: const EdgeInsets.all(15),
            decoration: BoxDecoration(color: isUser ? const Color(0xFFE5F3F0) : (isError ? const Color(0xFFFFEEEE) : Colors.white), borderRadius: BorderRadius.circular(16), border: Border.all(color: isError ? const Color(0xFFFFCCCC) : const Color(0xFFE5ECEF))),
            child: Text(m['text'] ?? '', style: const TextStyle(height: 1.45)),
          ));
        }).toList())),
        if (_busy) const Padding(padding: EdgeInsets.only(bottom: 8), child: Row(mainAxisAlignment: MainAxisAlignment.center, children: [
          SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)), SizedBox(width: 10), Text('Analisando os dados e preparando uma resposta...', style: TextStyle(color: Colors.black54, fontSize: 12)),
        ])),
        Padding(padding: const EdgeInsets.fromLTRB(16, 8, 16, 16), child: Row(children: [
          Expanded(child: TextField(controller: _prompt, minLines: 1, maxLines: 4, enabled: !_busy, decoration: InputDecoration(hintText: 'Pergunte sobre o JustPay...', filled: true, fillColor: Colors.white, border: OutlineInputBorder(borderRadius: BorderRadius.circular(16), borderSide: BorderSide.none)), onSubmitted: (_) => _send())),
          const SizedBox(width: 8),
          IconButton.filled(onPressed: _busy ? null : _send, icon: const Icon(Icons.send_rounded), style: IconButton.styleFrom(backgroundColor: _navy, foregroundColor: Colors.white)),
        ])),
      ]),
    ))),
  );
}


class _ReportsPage extends StatefulWidget {
  const _ReportsPage({super.key});
  @override
  State<_ReportsPage> createState() => _ReportsPageState();
}

class _ReportsPageState extends State<_ReportsPage> {
  bool _loading = true;
  bool _exporting = false;
  String? _error;
  Map<String, dynamic> _intelligence = {};
  List<Map<String, dynamic>> _financial = [];

  @override
  void initState() { super.initState(); _load(); }

  Future<void> _load() async {
    setState(() { _loading = true; _error = null; });
    try {
      final session = Supabase.instance.client.auth.currentSession;
      if (session == null) throw Exception('Sua sessão expirou. Entre novamente.');
      final response = await http.get(
        Uri.parse('$_apiBaseUrl/api/manager/intelligence'),
        headers: {'Authorization': 'Bearer ${session.accessToken}'},
      ).timeout(const Duration(seconds: 25));
      final data = jsonDecode(response.body);
      if (response.statusCode < 200 || response.statusCode >= 300) {
        throw Exception(data is Map ? (data['detail'] ?? 'Falha ao carregar inteligência comercial.') : 'Falha ao carregar inteligência comercial.');
      }
      if (data is! Map) throw Exception('Resposta inválida do painel comercial.');
      final finance = await Supabase.instance.client.from('manager_financial_entries')
        .select('entry_type,amount,category,description,occurred_on')
        .order('occurred_on', ascending: false).limit(500);
      if (mounted) setState(() {
        _intelligence = Map<String, dynamic>.from(data);
        _financial = (finance as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();
      });
    } catch (e) {
      if (mounted) setState(() => _error = e.toString().replaceFirst('Exception: ', ''));
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  double _sum(String kind) => _financial.where((r) => r['entry_type'] == kind)
    .fold<double>(0, (total, row) => total + ((row['amount'] as num?)?.toDouble() ?? 0));

  String _money(dynamic value) => 'R\$ ${(value is num ? value.toDouble() : double.tryParse(value.toString()) ?? 0).toStringAsFixed(2)}';

  Future<void> _exportPdf() async {
    if (_exporting) return;
    setState(() => _exporting = true);
    try {
      final doc = pw.Document();
      final stores = (_intelligence['stores'] as List? ?? []).whereType<Map>().toList();
      final products = (_intelligence['products'] as List? ?? []).whereType<Map>().toList();
      final generatedAt = DateTime.now().toLocal();
      doc.addPage(pw.MultiPage(
        build: (context) => [
          pw.Text('JustPay Manager', style: pw.TextStyle(fontSize: 22, fontWeight: pw.FontWeight.bold)),
          pw.SizedBox(height: 4),
          pw.Text('Relatório financeiro e inteligência comercial'),
          pw.Text('Gerado em: ${generatedAt.day.toString().padLeft(2, '0')}/${generatedAt.month.toString().padLeft(2, '0')}/${generatedAt.year}'),
          pw.SizedBox(height: 18),
          pw.Header(level: 1, child: pw.Text('Resumo financeiro')),
          pw.Text('Receitas registradas: ${_money(_sum('income'))}'),
          pw.Text('Despesas registradas: ${_money(_sum('expense'))}'),
          pw.Text('Saldo dos registros: ${_money(_sum('income') - _sum('expense'))}'),
          pw.Text('Lançamentos considerados: ${_financial.length}. Base limitada aos últimos 500 registros disponíveis.'),
          pw.SizedBox(height: 14),
          pw.Header(level: 1, child: pw.Text('Inteligência comercial por supermercado')),
          pw.Text('Eventos validados analisados: ${_intelligence['events_analyzed'] ?? 0}'),
          pw.Text('Mínimo de consumidores distintos por agrupamento: ${_intelligence['minimum_distinct_users'] ?? 10}'),
          if (stores.isEmpty) pw.Text('Ainda não há grupos de supermercados com volume suficiente para divulgação agregada.'),
          ...stores.map((store) => pw.Container(
            margin: const pw.EdgeInsets.only(top: 8),
            child: pw.Column(crossAxisAlignment: pw.CrossAxisAlignment.start, children: [
              pw.Text((store['store_name'] ?? 'Supermercado').toString(), style: pw.TextStyle(fontWeight: pw.FontWeight.bold)),
              pw.Text('${store['city'] ?? ''} / ${store['state'] ?? ''} · consumidores: ${store['distinct_users'] ?? 0} · compras validadas: ${store['validated_purchase_events'] ?? 0}'),
              pw.Text('Volume agregado registrado: ${_money(store['aggregate_sales_total_brl'])}'),
            ]),
          )),
          pw.SizedBox(height: 14),
          pw.Header(level: 1, child: pw.Text('Produtos e preços médios')),
          if (products.isEmpty) pw.Text('Não há produtos que atinjam o limite mínimo de consumidores distintos.'),
          ...products.map((product) => pw.Text(
            '${product['store_name'] ?? 'Loja'} · ${product['product_name'] ?? 'Produto'} · preço médio: ${_money(product['average_unit_price_brl'])} · consumidores: ${product['distinct_users'] ?? 0}',
          )),
          pw.SizedBox(height: 18),
          pw.Text('Metodologia e limitações', style: pw.TextStyle(fontWeight: pw.FontWeight.bold)),
          pw.Text('Os indicadores comerciais consideram somente compras validadas e consumidores com autorização agregada vigente. Grupos com menos de 10 consumidores distintos são suprimidos. Os valores financeiros são lançamentos internos e não representam faturamento conciliado. Os preços médios são derivados dos registros recebidos, não constituem cotação garantida em tempo real.'),
        ],
      ));
      await Printing.sharePdf(bytes: await doc.save(), filename: 'justpay-relatorio-${generatedAt.year}${generatedAt.month.toString().padLeft(2, '0')}${generatedAt.day.toString().padLeft(2, '0')}.pdf');
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Não foi possível gerar o PDF: ${e.toString()}')));
    } finally {
      if (mounted) setState(() => _exporting = false);
    }
  }

  Widget _metric(String title, String value, {String? subtitle}) => Card(
    elevation: 0, child: Padding(padding: const EdgeInsets.all(15), child: Column(
      crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(title, style: const TextStyle(color: Colors.black54, fontSize: 12)),
        const SizedBox(height: 5),
        Text(value, style: const TextStyle(fontSize: 21, fontWeight: FontWeight.w800, color: _navy)),
        if (subtitle != null) Text(subtitle, style: const TextStyle(fontSize: 11, color: Colors.black54)),
      ],
    )),
  );

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Relatórios', style: TextStyle(fontWeight: FontWeight.w800)),
      actions: [IconButton(onPressed: _loading ? null : _load, icon: const Icon(Icons.refresh_rounded))]),
    floatingActionButton: FloatingActionButton.extended(
      onPressed: (_loading || _exporting) ? null : _exportPdf,
      icon: const Icon(Icons.picture_as_pdf_rounded),
      label: Text(_exporting ? 'Preparando PDF...' : 'Exportar e compartilhar PDF'),
    ),
    body: _loading ? const Center(child: CircularProgressIndicator())
      : _error != null ? Center(child: Padding(padding: const EdgeInsets.all(24), child: Column(
          mainAxisSize: MainAxisSize.min, children: [
            const Icon(Icons.cloud_off_rounded, size: 42, color: _blue),
            const SizedBox(height: 12),
            const Text('Não foi possível carregar os relatórios.', style: TextStyle(fontWeight: FontWeight.w800)),
            const SizedBox(height: 8), Text(_error!, textAlign: TextAlign.center),
            const SizedBox(height: 14), FilledButton(onPressed: _load, child: const Text('Tentar novamente')),
          ],
        )))
      : ListView(padding: const EdgeInsets.fromLTRB(16, 14, 16, 100), children: [
          const Text('Resumo financeiro', style: TextStyle(fontSize: 20, fontWeight: FontWeight.w800, color: _navy)),
          _metric('Receitas registradas', _money(_sum('income'))),
          _metric('Despesas registradas', _money(_sum('expense'))),
          _metric('Saldo dos registros', _money(_sum('income') - _sum('expense')),
            subtitle: '${_financial.length} lançamentos considerados · até 500 registros'),
          const SizedBox(height: 16),
          const Text('Inteligência comercial', style: TextStyle(fontSize: 20, fontWeight: FontWeight.w800, color: _navy)),
          _metric('Compras validadas analisadas', '${_intelligence['events_analyzed'] ?? 0}',
            subtitle: 'Amostra de até 1.000 eventos'),
          _metric('Supermercados com dados agregados', '${(_intelligence['stores'] as List? ?? []).length}'),
          _metric('Produtos com dados agregados', '${(_intelligence['products'] as List? ?? []).length}',
            subtitle: 'Mínimo de ${_intelligence['minimum_distinct_users'] ?? 10} consumidores por agrupamento'),
          if ((_intelligence['stores'] as List? ?? []).isEmpty)
            const Card(elevation: 0, child: Padding(padding: EdgeInsets.all(16), child: Text('Ainda não há dados comerciais validados em volume suficiente. O painel será preenchido conforme os consumidores autorizarem o compartilhamento e os registros forem validados.'))),
          for (final store in (_intelligence['stores'] as List? ?? []).whereType<Map>())
            Card(elevation: 0, child: Padding(padding: const EdgeInsets.all(15), child: Column(
              crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text((store['store_name'] ?? 'Supermercado').toString(), style: const TextStyle(fontWeight: FontWeight.w800, color: _navy)),
                Text('${store['city'] ?? ''} / ${store['state'] ?? ''}'),
                const SizedBox(height: 5),
                Text('${store['distinct_users'] ?? 0} consumidores · ${store['validated_purchase_events'] ?? 0} compras validadas'),
                Text('Volume agregado: ${_money(store['aggregate_sales_total_brl'])}'),
              ],
            ))),
          const SizedBox(height: 12),
          const Text('Produtos e preços médios', style: TextStyle(fontSize: 17, fontWeight: FontWeight.w800, color: _navy)),
          for (final product in (_intelligence['products'] as List? ?? []).whereType<Map>())
            ListTile(
              contentPadding: EdgeInsets.zero,
              title: Text((product['product_name'] ?? 'Produto').toString()),
              subtitle: Text('${product['store_name'] ?? 'Loja'} · ${product['category'] ?? 'Geral'} · ${product['distinct_users'] ?? 0} consumidores'),
              trailing: Text(_money(product['average_unit_price_brl']), style: const TextStyle(fontWeight: FontWeight.w800, color: _blue)),
            ),
          const SizedBox(height: 20),
          const Text('Metodologia: somente compras validadas e consentimentos vigentes. Grupos com menos de 10 consumidores distintos são ocultados. Os preços refletem registros recebidos e não garantem cotação em tempo real.', style: TextStyle(fontSize: 11, color: Colors.black54)),
        ]),
  );
}



class _StoresPage extends StatefulWidget {
  const _StoresPage({super.key});
  @override
  State<_StoresPage> createState() => _StoresPageState();
}

class _StoresPageState extends State<_StoresPage> {
  bool _loading = true;
  String? _error;
  List<Map<String, dynamic>> _stores = [];

  @override
  void initState() { super.initState(); _load(); }

  Future<void> _load() async {
    setState(() { _loading = true; _error = null; });
    try {
      final rows = await Supabase.instance.client.from('justpay_stores')
        .select('id,name,brand,address,city,state,latitude,longitude,verification_status,active,created_at')
        .order('created_at', ascending: false).limit(500);
      if (mounted) setState(() => _stores = (rows as List).map((e) => Map<String, dynamic>.from(e as Map)).toList());
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _addStore() async {
    final keys = ['name','brand','address','city','state','latitude','longitude'];
    final controllers = {for (final key in keys) key: TextEditingController()};
    final labels = ['Nome do supermercado','Bandeira / marca','Endereço','Cidade','Estado (UF)','Latitude (opcional)','Longitude (opcional)'];
    final ok = await showDialog<bool>(context: context, builder: (ctx) => AlertDialog(
      title: const Text('Cadastrar supermercado'),
      content: SingleChildScrollView(child: Column(mainAxisSize: MainAxisSize.min, children: [
        for (var i = 0; i < keys.length; i++)
          Padding(padding: const EdgeInsets.only(bottom: 8), child: TextField(
            controller: controllers[keys[i]],
            keyboardType: i >= 5 ? const TextInputType.numberWithOptions(decimal: true, signed: true) : TextInputType.text,
            decoration: InputDecoration(labelText: labels[i]),
          )),
        const Text('A loja será cadastrada como pendente e não aparecerá no mapa dos consumidores até ser verificada.', style: TextStyle(fontSize: 12, color: Colors.black54)),
      ])),
      actions: [
        TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancelar')),
        FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Salvar')),
      ],
    ));
    if (ok != true) { for (final c in controllers.values) { c.dispose(); } return; }
    final name = controllers['name']!.text.trim();
    if (name.length < 2) {
      for (final c in controllers.values) { c.dispose(); }
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Informe o nome do supermercado.')));
      return;
    }
    final payload = <String, dynamic>{
      'name': name, 'brand': controllers['brand']!.text.trim(),
      'address': controllers['address']!.text.trim(), 'city': controllers['city']!.text.trim(),
      'state': controllers['state']!.text.trim().toUpperCase(), 'verification_status': 'pending',
      'created_by': Supabase.instance.client.auth.currentUser!.id,
    };
    for (final key in ['latitude','longitude']) {
      final value = controllers[key]!.text.trim();
      if (value.isNotEmpty) {
        final parsed = double.tryParse(value.replaceAll(',', '.'));
        if (parsed == null || (key == 'latitude' && (parsed < -90 || parsed > 90)) || (key == 'longitude' && (parsed < -180 || parsed > 180))) {
          for (final c in controllers.values) { c.dispose(); }
          if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('$key inválida.')));
          return;
        }
        payload[key] = parsed;
      }
    }
    try {
      final inserted = await Supabase.instance.client.from('justpay_stores').insert(payload).select('id').single();
      final user = Supabase.instance.client.auth.currentUser!;
      await Supabase.instance.client.from('manager_audit_logs').insert({
        'actor_id': user.id, 'action': 'create', 'module': 'Supermercados',
        'record_id': inserted['id'].toString(), 'summary': 'Supermercado cadastrado como pendente: $name',
      });
      await _load();
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Falha ao cadastrar: $e')));
    } finally {
      for (final c in controllers.values) { c.dispose(); }
    }
  }

  Future<void> _verify(Map<String, dynamic> store, String status) async {
    try {
      final id = store['id'].toString();
      await Supabase.instance.client.from('justpay_stores').update({
        'verification_status': status, 'updated_at': DateTime.now().toUtc().toIso8601String(),
      }).eq('id', id);
      final user = Supabase.instance.client.auth.currentUser!;
      await Supabase.instance.client.from('manager_audit_logs').insert({
        'actor_id': user.id, 'action': 'store_$status', 'module': 'Supermercados',
        'record_id': id, 'summary': 'Status da loja  alterado para $status.',
      });
      await _load();
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Falha ao atualizar a loja: $e')));
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Supermercados e cobertura', style: TextStyle(fontWeight: FontWeight.w800)),
      actions: [IconButton(onPressed: _loading ? null : _load, icon: const Icon(Icons.refresh_rounded))]),
    floatingActionButton: FloatingActionButton.extended(onPressed: _loading ? null : _addStore,
      icon: const Icon(Icons.add_business_rounded), label: const Text('Cadastrar loja')),
    body: _loading ? const Center(child: CircularProgressIndicator())
      : _error != null ? Center(child: Padding(padding: const EdgeInsets.all(24), child: Column(
          mainAxisSize: MainAxisSize.min, children: [
            const Text('Não foi possível carregar os supermercados.'),
            Text(_error!, textAlign: TextAlign.center),
            FilledButton(onPressed: _load, child: const Text('Tentar novamente')),
          ],
        )))
      : _stores.isEmpty ? const Center(child: Padding(padding: EdgeInsets.all(24), child: Text('Nenhum supermercado cadastrado. Adicione uma loja para começar a construir a cobertura do mapa.', textAlign: TextAlign.center)))
      : ListView(padding: const EdgeInsets.fromLTRB(12, 12, 12, 90), children: [
          Card(elevation: 0, child: Padding(padding: const EdgeInsets.all(15), child: Text(
            '${_stores.length} lojas cadastradas · ${_stores.where((s) => s['verification_status'] == 'verified' && s['active'] == true).length} verificadas e ativas',
            style: const TextStyle(fontWeight: FontWeight.w700, color: _navy),
          ))),
          for (final store in _stores)
            Card(elevation: 0, child: Padding(padding: const EdgeInsets.all(13), child: Column(
              crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text((store['name'] ?? '').toString(), style: const TextStyle(fontWeight: FontWeight.w800, color: _navy)),
                Text('${store['brand'] ?? ''} · ${store['city'] ?? ''}/${store['state'] ?? ''}'),
                Text((store['address'] ?? 'Endereço não informado').toString(), style: const TextStyle(fontSize: 12, color: Colors.black54)),
                Text('GPS: ${store['latitude'] ?? '—'}, ${store['longitude'] ?? '—'} · Status: ${store['verification_status'] ?? 'pending'}',
                  style: const TextStyle(fontSize: 11, color: Colors.black54)),
                if (store['verification_status'] != 'verified')
                  Align(alignment: Alignment.centerRight, child: TextButton.icon(
                    onPressed: () => _verify(store, 'verified'),
                    icon: const Icon(Icons.verified_outlined), label: const Text('Verificar loja'),
                  )),
              ],
            ))),
        ]),
  );
}



class _FinanceHistoryPage extends StatefulWidget {
  const _FinanceHistoryPage({super.key});
  @override
  State<_FinanceHistoryPage> createState() => _FinanceHistoryPageState();
}

class _FinanceHistoryPageState extends State<_FinanceHistoryPage> {
  bool loading = true;
  String? error;
  String period = '90';
  String search = '';
  List<Map<String, dynamic>> entries = [];

  @override
  void initState() { super.initState(); load(); }

  Future<void> load() async {
    setState(() { loading = true; error = null; });
    try {
      final rows = await Supabase.instance.client.from('manager_financial_entries')
        .select('id,entry_type,category,description,amount,occurred_on,reference_code')
        .order('occurred_on', ascending: false).limit(500);
      if (mounted) setState(() => entries = (rows as List).map((e) => Map<String, dynamic>.from(e as Map)).toList());
    } catch (e) { if (mounted) setState(() => error = e.toString()); }
    finally { if (mounted) setState(() => loading = false); }
  }

  List<Map<String, dynamic>> get filtered {
    final days = int.tryParse(period);
    final start = days == null ? null : DateTime.now().subtract(Duration(days: days));
    final q = search.trim().toLowerCase();
    return entries.where((r) {
      final date = DateTime.tryParse((r['occurred_on'] ?? '').toString());
      final validDate = start == null || (date != null && !date.isBefore(DateTime(start.year, start.month, start.day)));
      final text = ((r['category'] ?? '') .toString() + ' ' + (r['description'] ?? '').toString() + ' ' + (r['reference_code'] ?? '').toString()).toLowerCase();
      return validDate && (q.isEmpty || text.contains(q));
    }).toList();
  }

  double total(String type) => filtered.where((r) => r['entry_type'] == type)
    .fold<double>(0, (sum, r) => sum + ((r['amount'] as num?)?.toDouble() ?? 0));
  String money(double value) => 'R\$ ' + value.toStringAsFixed(2);

  Future<void> addEntry() async {
    final category = TextEditingController();
    final description = TextEditingController();
    final amount = TextEditingController();
    final date = TextEditingController(text: DateTime.now().toIso8601String().substring(0, 10));
    String type = 'expense';
    final ok = await showDialog<bool>(context: context, builder: (ctx) => StatefulBuilder(builder: (ctx, dialogSet) => AlertDialog(
      title: const Text('Novo lançamento'),
      content: SingleChildScrollView(child: Column(mainAxisSize: MainAxisSize.min, children: [
        DropdownButtonFormField<String>(value: type, decoration: const InputDecoration(labelText: 'Tipo'),
          items: const [DropdownMenuItem(value: 'income', child: Text('Receita')), DropdownMenuItem(value: 'expense', child: Text('Despesa'))],
          onChanged: (v) { if (v != null) dialogSet(() => type = v); }),
        TextField(controller: category, decoration: const InputDecoration(labelText: 'Categoria')),
        TextField(controller: description, decoration: const InputDecoration(labelText: 'Descrição')),
        TextField(controller: amount, keyboardType: const TextInputType.numberWithOptions(decimal: true), decoration: const InputDecoration(labelText: 'Valor (R\$)')),
        TextField(controller: date, decoration: const InputDecoration(labelText: 'Data (AAAA-MM-DD)')),
      ])),
      actions: [TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancelar')),
        FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Salvar'))],
    )));
    if (ok == true) {
      final value = double.tryParse(amount.text.trim().replaceAll(',', '.'));
      if (category.text.trim().isEmpty || value == null || value <= 0 || DateTime.tryParse(date.text.trim()) == null) {
        if (mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Categoria, valor positivo e data válida são obrigatórios.')));
      } else {
        try {
          final user = Supabase.instance.client.auth.currentUser;
          if (user == null) throw Exception('Sessão expirada.');
          await Supabase.instance.client.from('manager_financial_entries').insert({
            'entry_type': type, 'category': category.text.trim(), 'description': description.text.trim(),
            'amount': value, 'currency': 'BRL', 'occurred_on': date.text.trim(), 'created_by': user.id,
          });
          await Supabase.instance.client.from('manager_audit_logs').insert({
            'actor_id': user.id, 'action': 'create', 'module': 'Financeiro', 'summary': 'Lançamento financeiro criado',
          });
          await load();
        } catch (e) { if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Falha ao salvar: ' + e.toString()))); }
      }
    }
    category.dispose(); description.dispose(); amount.dispose(); date.dispose();
  }

  Widget metric(String label, double value, Color color) => Card(elevation: 0, child: Padding(
    padding: const EdgeInsets.all(13), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Text(label, style: const TextStyle(fontSize: 12, color: Colors.black54)), const SizedBox(height: 5),
      Text(money(value), style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800, color: color)),
    ]),
  ));

  @override
  Widget build(BuildContext context) {
    final income = total('income'), expense = total('expense'), maxTotal = [income, expense, 1.0].reduce((a, b) => a > b ? a : b);
    final groups = <String, double>{};
    for (final row in filtered.where((r) => r['entry_type'] == 'expense')) {
      final key = (row['category'] ?? 'Sem categoria').toString();
      groups[key] = (groups[key] ?? 0) + ((row['amount'] as num?)?.toDouble() ?? 0);
    }
    final categories = groups.entries.toList()..sort((a, b) => b.value.compareTo(a.value));
    return Scaffold(
      appBar: AppBar(title: const Text('Histórico financeiro'), actions: [IconButton(onPressed: load, icon: const Icon(Icons.refresh))]),
      floatingActionButton: FloatingActionButton.extended(onPressed: addEntry, icon: const Icon(Icons.add), label: const Text('Lançamento')),
      body: loading ? const Center(child: CircularProgressIndicator()) : error != null
        ? Center(child: Padding(padding: const EdgeInsets.all(20), child: Column(mainAxisSize: MainAxisSize.min, children: [
            const Text('Falha ao carregar o histórico.'), Text(error!, style: const TextStyle(fontSize: 11)),
            FilledButton(onPressed: load, child: const Text('Tentar novamente')),
          ])))
        : ListView(padding: const EdgeInsets.fromLTRB(14, 12, 14, 96), children: [
            DropdownButtonFormField<String>(value: period, decoration: const InputDecoration(labelText: 'Período', border: OutlineInputBorder()),
              items: const [DropdownMenuItem(value: '30', child: Text('Últimos 30 dias')), DropdownMenuItem(value: '90', child: Text('Últimos 90 dias')),
                DropdownMenuItem(value: '365', child: Text('Últimos 12 meses')), DropdownMenuItem(value: 'all', child: Text('Todo o histórico carregado'))],
              onChanged: (v) { if (v != null) setState(() => period = v); }),
            const SizedBox(height: 10),
            Row(children: [Expanded(child: metric('Receitas', income, Colors.green.shade700)), const SizedBox(width: 8), Expanded(child: metric('Despesas', expense, Colors.red.shade700))]),
            metric('Saldo do período', income - expense, income >= expense ? Colors.green.shade800 : Colors.red.shade800),
            Card(elevation: 0, child: Padding(padding: const EdgeInsets.all(15), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              const Text('Comparativo financeiro', style: TextStyle(fontWeight: FontWeight.w800, color: _navy)),
              const SizedBox(height: 12), Text('Receitas · ' + money(income)),
              LinearProgressIndicator(value: income / maxTotal, minHeight: 9, color: Colors.green.shade600),
              const SizedBox(height: 12), Text('Despesas · ' + money(expense)),
              LinearProgressIndicator(value: expense / maxTotal, minHeight: 9, color: Colors.red.shade600),
              const SizedBox(height: 7), const Text('Barras proporcionais ao maior total do período.', style: TextStyle(fontSize: 11, color: Colors.black54)),
            ]))),
            if (categories.isNotEmpty) Card(elevation: 0, child: Padding(padding: const EdgeInsets.all(15), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              const Text('Despesas por categoria', style: TextStyle(fontWeight: FontWeight.w800, color: _navy)),
              const SizedBox(height: 10),
              for (final item in categories.take(8)) Padding(padding: const EdgeInsets.only(bottom: 9), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [Expanded(child: Text(item.key)), Text(money(item.value))]),
                LinearProgressIndicator(value: item.value / (categories.first.value == 0 ? 1 : categories.first.value), minHeight: 7),
              ])),
            ]))),
            TextField(decoration: const InputDecoration(labelText: 'Pesquisar categoria, descrição ou referência', prefixIcon: Icon(Icons.search), border: OutlineInputBorder()),
              onChanged: (v) => setState(() => search = v)),
            const SizedBox(height: 10),
            Text(filtered.length.toString() + ' lançamentos exibidos · limite de 500 registros carregados', style: const TextStyle(fontSize: 12, color: Colors.black54)),
            if (filtered.isEmpty) const Card(elevation: 0, child: Padding(padding: EdgeInsets.all(20), child: Text('Nenhum lançamento encontrado neste período.')))
            else for (final row in filtered) Card(elevation: 0, child: ListTile(
              leading: Icon(row['entry_type'] == 'income' ? Icons.arrow_downward : Icons.arrow_upward,
                color: row['entry_type'] == 'income' ? Colors.green.shade700 : Colors.red.shade700),
              title: Text((row['description'] ?? row['category'] ?? 'Lançamento').toString()),
              subtitle: Text((row['category'] ?? 'Sem categoria').toString() + ' · ' + (row['occurred_on'] ?? '').toString()),
              trailing: Text(money((row['amount'] as num?)?.toDouble() ?? 0),
                style: TextStyle(fontWeight: FontWeight.w800, color: row['entry_type'] == 'income' ? Colors.green.shade700 : Colors.red.shade700)),
            )),
          ]),
    );
  }
}
