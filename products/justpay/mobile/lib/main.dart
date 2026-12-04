import 'dart:convert';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:image_picker/image_picker.dart';
import 'package:http/http.dart' as http;
import 'package:supabase_flutter/supabase_flutter.dart';

const _navy = Color(0xFF102B43);
const _blue = Color(0xFF1D5872);
const _mint = Color(0xFF8FE0C4);
const _canvas = Color(0xFFF4F7F8);
const _supabaseUrl = 'https://arqkeckbndgtjuzsdbyd.supabase.co';
const _publishableKey = 'sb_publishable_l0npkov-5vBmGEwMx5DTag_mpbTg5yM';
const _apiUrl = 'https://justpay-ai-api-cs2f.onrender.com';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await Supabase.initialize(url: _supabaseUrl, anonKey: _publishableKey);
  runApp(const JustPayApp());
}

class JustPayApp extends StatelessWidget {
  const JustPayApp({super.key});
  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'JustPay',
    debugShowCheckedModeBanner: false,
    theme: ThemeData(
      useMaterial3: true,
      scaffoldBackgroundColor: _canvas,
      colorScheme: ColorScheme.fromSeed(seedColor: _blue),
      appBarTheme: const AppBarTheme(backgroundColor: _canvas, foregroundColor: _navy, elevation: 0),
    ),
    home: testMode ? const _LoginPage() : const _AuthGate(),
  );
}

class _AuthGate extends StatelessWidget {
  const _AuthGate();
  @override
  Widget build(BuildContext context) => StreamBuilder<AuthState>(
    stream: Supabase.instance.client.auth.onAuthStateChange,
    builder: (context, snapshot) => Supabase.instance.client.auth.currentSession == null
      ? const _LoginPage() : const JustPayHomePage(),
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
  final _name = TextEditingController();
  bool _register = false;
  bool _busy = false;
  String? _message;

  @override
  void dispose() { _email.dispose(); _password.dispose(); _name.dispose(); super.dispose(); }

  Future<void> _submit() async {
    setState(() { _busy = true; _message = null; });
    try {
      final auth = Supabase.instance.client.auth;
      if (_register) {
        final response = await auth.signUp(
          email: _email.text.trim(),
          password: _password.text,
          data: {'display_name': _name.text.trim()},
        );
        if (response.session == null) {
          _message = 'Cadastro iniciado. Confirme seu e-mail para entrar.';
        }
      } else {
        await auth.signInWithPassword(email: _email.text.trim(), password: _password.text);
      }
    } on AuthException catch (e) {
      _message = e.message;
    } catch (_) {
      _message = 'Não foi possível concluir. Verifique sua conexão e tente novamente.';
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(child: Center(child: SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: ConstrainedBox(constraints: const BoxConstraints(maxWidth: 440), child: Container(
        padding: const EdgeInsets.all(24),
        decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(28), border: Border.all(color: const Color(0xFFE6ECEF))),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          const CircleAvatar(radius: 30, backgroundColor: _navy, child: Icon(Icons.shopping_basket_rounded, color: _mint, size: 30)),
          const SizedBox(height: 18),
          const Text('JUSTPAY', textAlign: TextAlign.center, style: TextStyle(letterSpacing: 2.4, fontSize: 12, color: _blue, fontWeight: FontWeight.w900)),
          const SizedBox(height: 8),
          Text(_register ? 'Crie sua conta' : 'Seu dinheiro, sob controle', textAlign: TextAlign.center, style: const TextStyle(fontSize: 25, color: _navy, fontWeight: FontWeight.w800)),
          const SizedBox(height: 7),
          const Text('Planeje suas compras, acompanhe gastos e confira seus cupons.', textAlign: TextAlign.center, style: TextStyle(color: Colors.black54, height: 1.4)),
          const SizedBox(height: 24),
          if (_register) ...[
            TextField(controller: _name, decoration: const InputDecoration(labelText: 'Nome', border: OutlineInputBorder())),
            const SizedBox(height: 12),
          ],
          TextField(controller: _email, keyboardType: TextInputType.emailAddress, decoration: const InputDecoration(labelText: 'E-mail', border: OutlineInputBorder())),
          const SizedBox(height: 12),
          TextField(controller: _password, obscureText: true, decoration: const InputDecoration(labelText: 'Senha', border: OutlineInputBorder()), onSubmitted: (_) => _submit()),
          if (_message != null) Padding(padding: const EdgeInsets.only(top: 12), child: Text(_message!, style: const TextStyle(color: _blue))),
          const SizedBox(height: 18),
          FilledButton(onPressed: _busy ? null : _submit, style: FilledButton.styleFrom(backgroundColor: _navy, padding: const EdgeInsets.all(15)), child: Text(_busy ? 'Aguarde...' : _register ? 'Criar conta' : 'Entrar')),
          TextButton(onPressed: _busy ? null : () => setState(() { _register = !_register; _message = null; }), child: Text(_register ? 'Já tenho conta' : 'Criar uma conta gratuita')),
        ]),
      )),
    ))),
  );
}

class JustPayHomePage extends StatefulWidget {
  const JustPayHomePage({super.key});
  @override
  State<JustPayHomePage> createState() => _JustPayHomePageState();
}

class _JustPayHomePageState extends State<JustPayHomePage> {
  final _client = Supabase.instance.client;
  final _picker = ImagePicker();
  final _item = TextEditingController();
  final _budget = TextEditingController();
  List<Map<String, dynamic>> _lists = [];
  List<Map<String, dynamic>> _items = [];
  String? _listId;
  bool _busy = true;
  bool _sounds = true;
  bool _haptics = true;
  String? _notice;
  int _tab = 0;

  @override
  void initState() { super.initState(); _loadLists(); }
  @override
  void dispose() { _item.dispose(); _budget.dispose(); super.dispose(); }

  Future<void> _feedback() async {
    if (_haptics) await HapticFeedback.selectionClick();
    if (_sounds) { try { await SystemSound.play(SystemSoundType.click); } catch (_) {} }
  }

  Future<void> _loadLists() async {
    setState(() { _busy = true; _notice = null; });
    try {
      final rows = await _client.from('shopping_lists').select().eq('user_id', _client.auth.currentUser!.id).eq('status', 'active').order('created_at', ascending: false);
      _lists = List<Map<String, dynamic>>.from(rows);
      if (_lists.isNotEmpty) {
        _listId ??= _lists.first['id'] as String;
        if (!_lists.any((e) => e['id'] == _listId)) _listId = _lists.first['id'] as String;
        await _loadItems();
      } else {
        _listId = null; _items = [];
      }
    } catch (_) {
      _notice = 'Não foi possível carregar suas listas. Confirme se a estrutura SQL do JustPay foi aplicada no Supabase.';
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _loadItems() async {
    if (_listId == null) return;
    final rows = await _client.from('shopping_items').select().eq('list_id', _listId!).order('created_at');
    _items = List<Map<String, dynamic>>.from(rows);
  }

  Future<void> _createList() async {
    try {
      final row = await _client.from('shopping_lists').insert({'user_id': _client.auth.currentUser!.id, 'title': 'Minha lista'}).select().single();
      _listId = row['id'] as String;
      await _loadLists();
    } catch (_) { _show('Não foi possível criar a lista. Verifique o banco de dados.'); }
  }

  Future<void> _addItem() async {
    final name = _item.text.trim();
    if (name.isEmpty) return;
    try {
      if (_listId == null) await _createList();
      if (_listId == null) return;
      await _client.from('shopping_items').insert({'list_id': _listId, 'item_name': name, 'quantity': 1});
      _item.clear(); await _loadLists();
    } catch (_) { _show('Não foi possível salvar o item.'); }
  }

  Future<void> _toggleItem(Map<String, dynamic> item, bool value) async {
    try {
      await _client.from('shopping_items').update({'collected': value}).eq('id', item['id']);
      await _loadLists();
    } catch (_) { _show('Não foi possível atualizar o item.'); }
  }

  Future<void> _setBudget() async {
    final parsed = double.tryParse(_budget.text.replaceAll(',', '.'));
    if (parsed == null || parsed < 0 || _listId == null) { _show('Informe um orçamento válido e crie uma lista.'); return; }
    try {
      await _client.from('shopping_lists').update({'target_budget': parsed}).eq('id', _listId!);
      _budget.clear(); await _loadLists(); _show('Orçamento salvo.');
    } catch (_) { _show('Não foi possível salvar o orçamento.'); }
  }

  Future<void> _captureReceipt() async {
    final file = await _picker.pickImage(source: ImageSource.camera, imageQuality: 75, maxWidth: 1800);
    if (file == null) return;
    _show('Analisando imagem com a IA...');
    try {
      final bytes = await File(file.path).readAsBytes();
      final response = await http.post(
        Uri.parse('$_apiUrl/api/ai/assistant'),
        headers: {'Authorization': 'Bearer ${_client.auth.currentSession!.accessToken}', 'Content-Type': 'application/json'},
        body: jsonEncode({'message': 'Analise este cupom fiscal de compra. Extraia estabelecimento, itens, quantidades, preços e total. Aponte dúvidas sem inventar dados.', 'images': ['data:image/jpeg;base64,${base64Encode(bytes)}'], 'task': 'receipt_analysis'}),
      );
      final data = jsonDecode(response.body);
      if (response.statusCode >= 200 && response.statusCode < 300) {
        _show((data['answer'] ?? data.toString()).toString());
      } else {
        _show('A análise não foi concluída (HTTP ${response.statusCode}).');
      }
    } catch (_) { _show('Falha ao enviar a imagem para análise. Tente novamente.'); }
  }

  void _show(String text) {
    if (!mounted) return;
    ScaffoldMessenger.of(context)..hideCurrentSnackBar()..showSnackBar(SnackBar(content: Text(text), duration: const Duration(seconds: 5)));
  }

  double get _budgetValue {
    for (final row in _lists) {
      if (row['id'] == _listId) return (row['target_budget'] as num?)?.toDouble() ?? 0;
    }
    return 0;
  }
  double get _total => _items.fold(0, (sum, e) => sum + ((e['expected_unit_price'] as num?)?.toDouble() ?? 0) * ((e['quantity'] as num?)?.toDouble() ?? 1));
  int get _pending => _items.where((e) => e['collected'] != true).length;

  @override
  Widget build(BuildContext context) {
    final pages = [_home(), _listPage(), _receiptPage(), _settings()];
    return Scaffold(
      body: SafeArea(child: _busy && _lists.isEmpty
        ? const Center(child: CircularProgressIndicator())
        : AnimatedSwitcher(duration: const Duration(milliseconds: 220), child: KeyedSubtree(key: ValueKey(_tab), child: pages[_tab]))),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tab,
        onDestinationSelected: (v) { _feedback(); setState(() => _tab = v); },
        destinations: const [
          NavigationDestination(icon: Icon(Icons.home_outlined), selectedIcon: Icon(Icons.home), label: 'Início'),
          NavigationDestination(icon: Icon(Icons.checklist_outlined), selectedIcon: Icon(Icons.checklist), label: 'Lista'),
          NavigationDestination(icon: Icon(Icons.receipt_long_outlined), selectedIcon: Icon(Icons.receipt_long), label: 'Cupons'),
          NavigationDestination(icon: Icon(Icons.tune), label: 'Ajustes'),
        ],
      ),
    );
  }

  Widget _home() => ListView(padding: const EdgeInsets.all(22), children: [
    Row(children: [
      const CircleAvatar(backgroundColor: _navy, child: Icon(Icons.shopping_basket, color: _mint)),
      const SizedBox(width: 12),
      const Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [Text('JUSTPAY', style: TextStyle(letterSpacing: 2, fontSize: 11, color: _blue, fontWeight: FontWeight.w900)), Text('Seu dinheiro, sob controle', style: TextStyle(color: _navy, fontWeight: FontWeight.w800))])),
      IconButton(onPressed: () async { await _client.auth.signOut(); }, icon: const Icon(Icons.logout)),
    ]),
    const SizedBox(height: 26),
    const Text('Olá! Vamos comprar\ncom inteligência?', style: TextStyle(fontSize: 28, height: 1.15, color: _navy, fontWeight: FontWeight.w800)),
    const SizedBox(height: 18),
    Container(padding: const EdgeInsets.all(20), decoration: BoxDecoration(gradient: const LinearGradient(colors: [_navy, _blue]), borderRadius: BorderRadius.circular(24)), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      const Text('ORÇAMENTO DA COMPRA', style: TextStyle(color: Colors.white70, fontSize: 10, letterSpacing: 1.5, fontWeight: FontWeight.w800)),
      const SizedBox(height: 10),
      Text(_budgetValue > 0 ? 'R\$ ${_budgetValue.toStringAsFixed(2)}' : 'Ainda não definido', style: const TextStyle(color: Colors.white, fontSize: 25, fontWeight: FontWeight.w800)),
      Text('Estimativa da lista: R\$ ${_total.toStringAsFixed(2)}', style: const TextStyle(color: Colors.white70)),
      const SizedBox(height: 12),
      TextField(controller: _budget, keyboardType: const TextInputType.numberWithOptions(decimal: true), style: const TextStyle(color: Colors.white), decoration: InputDecoration(hintText: 'Definir limite em R\$', hintStyle: const TextStyle(color: Colors.white60), enabledBorder: OutlineInputBorder(borderSide: BorderSide(color: Colors.white38), borderRadius: BorderRadius.circular(12)), focusedBorder: OutlineInputBorder(borderSide: BorderSide(color: _mint), borderRadius: BorderRadius.circular(12)))),
      const SizedBox(height: 10),
      FilledButton(onPressed: _setBudget, style: FilledButton.styleFrom(backgroundColor: _mint, foregroundColor: _navy), child: const Text('Salvar orçamento')),
    ])),
    const SizedBox(height: 18),
    Row(children: [
      Expanded(child: _action(Icons.playlist_add, 'Minha lista', () => setState(() => _tab = 1))),
      const SizedBox(width: 12),
      Expanded(child: _action(Icons.camera_alt_outlined, 'Ler cupom', _captureReceipt)),
    ]),
    const SizedBox(height: 18),
    if (_notice != null) Text(_notice!, style: const TextStyle(color: Colors.red)),
    Text('Itens pendentes: $_pending', style: const TextStyle(color: _navy, fontWeight: FontWeight.w700)),
  ]);

  Widget _action(IconData icon, String label, VoidCallback action) => FilledButton.tonalIcon(onPressed: action, icon: Icon(icon), label: Text(label), style: FilledButton.styleFrom(padding: const EdgeInsets.symmetric(vertical: 18)));

  Widget _listPage() => ListView(padding: const EdgeInsets.all(20), children: [
    Row(children: [const Expanded(child: Text('Minha lista', style: TextStyle(fontSize: 27, fontWeight: FontWeight.w800, color: _navy))), IconButton(onPressed: _createList, icon: const Icon(Icons.add_circle_outline))]),
    const SizedBox(height: 10),
    Row(children: [Expanded(child: TextField(controller: _item, decoration: const InputDecoration(hintText: 'Adicionar produto', border: OutlineInputBorder()), onSubmitted: (_) => _addItem())), IconButton(onPressed: _addItem, icon: const Icon(Icons.add_circle, color: _blue, size: 32))]),
    const SizedBox(height: 15),
    if (_lists.isEmpty) const Text('Crie sua primeira lista para começar.'),
    ..._items.map((item) => Card(elevation: 0, color: Colors.white, child: CheckboxListTile(value: item['collected'] == true, onChanged: (v) => _toggleItem(item, v ?? false), title: Text(item['item_name'] as String, style: TextStyle(decoration: item['collected'] == true ? TextDecoration.lineThrough : null)), subtitle: Text('Quantidade: ${item['quantity']}')))),
    const SizedBox(height: 10),
    Text('Faltam $_pending itens para concluir sua lista.', style: const TextStyle(color: _blue, fontWeight: FontWeight.w700)),
  ]);

  Widget _receiptPage() => ListView(padding: const EdgeInsets.all(22), children: [
    const Text('Conferir cupom', style: TextStyle(fontSize: 27, color: _navy, fontWeight: FontWeight.w800)),
    const SizedBox(height: 10),
    const Text('Fotografe seu cupom para receber uma análise assistida por IA. Confira os dados extraídos antes de tomar qualquer decisão.'),
    const SizedBox(height: 20),
    FilledButton.icon(onPressed: _captureReceipt, icon: const Icon(Icons.camera_alt), label: const Text('Fotografar cupom')),
    const SizedBox(height: 12),
    const Text('A análise atual não salva automaticamente o documento nem gera uma reclamação formal. Essas funções serão ativadas após a implementação do armazenamento seguro e do fluxo de revisão.'),
  ]);

  Widget _settings() => ListView(padding: const EdgeInsets.all(22), children: [
    const Text('Ajustes', style: TextStyle(fontSize: 27, color: _navy, fontWeight: FontWeight.w800)),
    SwitchListTile(title: const Text('Sons da interface'), value: _sounds, onChanged: (v) => setState(() => _sounds = v)),
    SwitchListTile(title: const Text('Resposta tátil'), value: _haptics, onChanged: (v) => setState(() => _haptics = v)),
    ListTile(title: const Text('Sair da conta'), leading: const Icon(Icons.logout), onTap: () => _client.auth.signOut()),
    const Text('Versão 0.2.0 · JustPay em desenvolvimento', style: TextStyle(color: Colors.black54)),
  ]);
}
