# JustPay — visão do produto e arquitetura oficial

**Status:** especificação de produto consolidada a partir das decisões do proprietário em 2026-12-05.  
**Escopo:** JustPay Manager (uso interno) e JustPay AI (aplicativo do consumidor).

## 1. Ecossistema e separação dos aplicativos

O ecossistema terá dois aplicativos distintos, apoiados por infraestrutura e inteligência compartilhadas:

1. **JustPay Manager:** aplicativo administrativo privado, operado exclusivamente pela Innova XR e pelo proprietário. É o centro de comando da operação, dos departamentos, dos dados, da inteligência comercial e da monetização. Não é o aplicativo do consumidor.
2. **JustPay AI:** aplicativo destinado ao consumidor. Ajuda as pessoas a planejar compras, respeitar o orçamento, acompanhar itens no carrinho, comparar preços e conferir divergências entre preços anunciados e cobrados.

O Manager não deve se transformar em um conjunto de aplicativos separados por departamento. Os departamentos ficam integrados em um único app, com módulos, permissões, navegação e dados coerentes. O Copilot é integrado ao Manager.

O acesso administrativo deve ser restrito ao proprietário e às pessoas formalmente autorizadas pela Innova XR. A concessão de acesso a colaboradores deve ser explícita, individual, auditável e baseada em menor privilégio. Clientes comerciais não recebem acesso ao Manager nem a dados brutos dos consumidores; recebem apenas produtos e resultados comerciais autorizados.

## 2. JustPay Manager — departamentos integrados

O Manager deverá concentrar:

- **Visão geral:** indicadores operacionais, estado da plataforma, alertas e resumo executivo.
- **Financeiro:** receitas, despesas, custos, fluxo financeiro, orçamento e conciliação, sempre diferenciando valores reais, estimativas e projeções.
- **Usuários e acessos:** administração de contas administrativas, papéis, convites, permissões e auditoria. Dados pessoais de consumidores só podem ser acessados quando estritamente necessário, autorizado e compatível com a finalidade.
- **Operações do JustPay AI:** disponibilidade, qualidade de dados, uso, falhas, suporte e indicadores do aplicativo consumidor.
- **Inteligência de consumo:** ingestão controlada, qualidade, agregação, séries históricas, tendências, sazonalidade, categorias e comparações estatísticas.
- **Mapa e inteligência de preços:** cobertura geográfica, preços observados, médias/faixas, atualização, origem e confiabilidade.
- **Relatórios comerciais:** criação, revisão, versionamento e exportação de relatórios PDF e painéis para supermercados e parceiros.
- **Parceiros e comercial:** cadastro de empresas, contratos, produtos contratados, permissões e faturamento.
- **Catálogo e taxonomia:** produtos, categorias, marcas, unidades, códigos e correspondência entre rótulos e recibos.
- **Auditoria, segurança e privacidade:** trilhas de auditoria, controles de acesso, consentimentos quando aplicáveis, solicitações de titulares, retenção e incidentes.
- **Configurações:** integrações, limites, políticas, fontes de dados e parâmetros operacionais.

### 2.1 JustPay Copilot no Manager

Um Copilot integrado, com dois contextos funcionais e permissões separadas:

**Modo Manager:** ajuda a administrar a operação, analisar custos, finanças, infraestrutura, usuários administrativos, indicadores e desempenho do ecossistema.

**Modo Inteligência Comercial:** interpreta dados agregados de consumo e preços; cria relatórios; explica tendências; compara períodos e regiões quando houver cobertura suficiente; sugere categorias, produtos, sortimento, campanhas e oportunidades comerciais.

O Copilot deve:
- responder de forma natural, direta e proporcional à pergunta;
- consultar ferramentas e dados autorizados, em vez de inventar números;
- indicar período, cobertura, origem e limitações dos dados;
- separar fatos observados, estimativas, hipóteses e recomendações;
- apresentar evidências e grau/limitação de confiança;
- não sugerir que uma função está disponível se ainda não foi implementada;
- não expor dados identificáveis, compras individuais ou rotinas de pessoas/famílias;
- respeitar permissões por departamento e por cliente comercial.

## 3. JustPay AI — propósito e experiência do consumidor

O propósito principal do JustPay AI é ajudar o consumidor a **não gastar mais do que planejou durante as compras**, tornando a compra mais previsível, organizada e verificável.

O app deverá funcionar como um assistente de compras e um caixa inteligente de acompanhamento, sem pressupor que substitui o caixa ou o sistema de pagamento do supermercado.

### 3.1 Cadastro e identidade

- Cadastro manual e opção de autenticação por conta Google.
- Atribuição de um identificador JustPay único para cada conta recém-criada.
- O identificador interno não deve expor dados pessoais nem ser usado como senha ou credencial.
- Termos e condições, aviso de privacidade, preferências e controles de conta.
- Permissões nativas do dispositivo solicitadas no momento em que a função precisar delas, com explicação clara (por exemplo, câmera e localização).
- A pessoa deve poder compreender e gerir as finalidades de tratamento de seus dados, conforme os direitos aplicáveis.

### 3.2 Orçamento e carrinho inteligente

- O consumidor define um orçamento para a compra.
- O app soma os itens registrados e mostra o total estimado e o saldo restante.
- Alertas visuais graduais quando o gasto se aproxima do limite e alerta claro quando o ultrapassa.
- Inclusão de mais de uma unidade do mesmo item, alteração de quantidade e remoção de itens.
- O app deve deixar claro que o total é uma estimativa até a confirmação no caixa, pois preços, promoções, pesagem, impostos e disponibilidade podem variar.

### 3.3 Leitura de produtos nas gôndolas

- A câmera e a IA reconhecem rótulos/embalagens e, quando possível, etiquetas de preço nas prateleiras.
- Cada produto identificado pode ser adicionado ao carrinho virtual como em um caixa de supermercado.
- O consumidor pode confirmar, corrigir, aumentar quantidade ou remover itens.
- A leitura deve indicar confiança e pedir confirmação quando houver ambiguidade.
- O app deve evitar adicionar produtos automaticamente quando não conseguir identificá-los com segurança.
- Considerar código de barras, OCR de rótulo e reconhecimento visual como sinais complementares; não depender exclusivamente de uma imagem da embalagem.
- Distinguir preço por unidade, peso, volume, promoção, clube de fidelidade e condições específicas.

### 3.4 Lista de compras assistida por IA

- O usuário pode criar uma lista manualmente ou pedir à IA para organizá-la.
- A IA pode estruturar itens por categoria, quantidade e prioridade, com base apenas nas informações fornecidas ou em preferências autorizadas.
- Quando um item da lista for reconhecido e confirmado no carrinho, marcar como coletado com indicação visual/animada.
- Se o usuário estiver finalizando e ainda houver itens não coletados, mostrar um alerta visual.
- O usuário pode ignorar, substituir ou remover itens; a IA não deve presumir que toda sugestão é obrigatória.

### 3.5 Mapa de supermercados e preços

- Mapa com supermercados e informações de preços por produto/categoria.
- Exibir faixas e médias de preços observados, data/hora da última atualização, quantidade de observações e nível de cobertura.
- A expressão “tempo real” só poderá ser usada quando houver uma fonte com atualização realmente próxima do tempo real; caso contrário, mostrar a atualização efetiva e chamar o dado de recente/histórico.
- A origem pode incluir contribuições dos usuários, fontes autorizadas de parceiros e outras fontes lícitas, com validação e detecção de anomalias.
- Comparações devem considerar região, unidade de medida, marca/variante, tamanho da embalagem, promoções e condições para não induzir a erro.
- Integração com serviço de mapas e dados de estabelecimentos dependerá de fornecedor, licenças, custos e disponibilidade.

### 3.6 Conferência no caixa e análise de cupom fiscal

- Antes de pagar, o consumidor compara o carrinho estimado do JustPay com o total apresentado pelo caixa.
- Depois da compra, pode fotografar/escanear o cupom fiscal.
- OCR e IA extraem itens, quantidades, preços, descontos e totais, e cruzam essas informações com os produtos e preços registrados no app.
- Identificar possíveis divergências: preço anunciado versus cobrado, quantidade, desconto ausente, item duplicado ou total incompatível.
- Mostrar o trecho/imagem relevante do cupom e explicar a divergência, sem declarar fraude automaticamente.
- Gerar um relatório de conferência com data e hora do processamento, itens envolvidos, valores, cálculo e evidência visual.
- Marca d'água e metadados podem ajudar a documentar a análise, mas não tornam a imagem prova incontestável nem garantem autenticidade. Preservar o original e distinguir original, anotação e resultado da IA.
- Orientar o usuário a solicitar esclarecimento ao estabelecimento; qualquer comunicação externa deve depender de sua confirmação.
- Prever revisão humana quando o OCR ou a correspondência tiver baixa confiança.

## 4. Inteligência de monetização e produtos comerciais

A estratégia de monetização é oferecer inteligência de mercado derivada de dados de consumo e preços, agregados e protegidos, para supermercados e parceiros comerciais.

Produtos potenciais:
- relatórios de comportamento agregado por categoria e período;
- tendências, sazonalidade e evolução de procura;
- comparativos regionais, quando houver amostra suficiente;
- mapas e faixas de preços;
- oportunidades de sortimento e sugestões de categorias/produtos;
- análises de campanhas e variações de preço;
- painéis e consultas ao Copilot empresarial;
- relatórios PDF com metodologia, período, cobertura, limitações e data de atualização.

O produto comercial não é a venda de históricos individuais. Não vender nem disponibilizar recibos, cestas, trajetórias, perfis identificáveis ou rotinas de pessoas/famílias. A monetização deve ocorrer sobre análises estatísticas e agregadas cuja divulgação tenha sido validada.

## 5. Governança de dados, privacidade e segurança

A coleta e o uso de dados devem ser concebidos desde o início segundo a LGPD e demais normas aplicáveis. Termos de uso, isoladamente, não legitimam qualquer uso. Cada finalidade precisa de base legal adequada, transparência e controles proporcionais.

Requisitos de arquitetura:
- inventário de dados, finalidade, origem, base legal, retenção e compartilhamentos;
- minimização: coletar apenas o necessário;
- separar dados de conta/identidade, dados operacionais e conjuntos analíticos;
- pseudonimização para operações internas quando aplicável e anonimização robusta antes de disponibilizar estatísticas comerciais;
- controles contra reidentificação por filtros, pequenos grupos, cruzamentos e consultas repetidas;
- limites mínimos de amostra definidos por avaliação de risco, não um número universal presumido seguro;
- supressão/agrupamento de células pequenas e controle de consultas;
- criptografia, RLS, menor privilégio, segregação de ambientes e trilhas de auditoria;
- políticas de retenção, exclusão, correção, acesso e atendimento aos direitos dos titulares;
- avaliação de impacto e revisão jurídica/privacidade antes de comercializar conjuntos ou relatórios;
- contratos com parceiros que proíbam reidentificação, tentativa de inferir indivíduos e uso fora da finalidade;
- não enviar dados pessoais ou recibos identificáveis a modelos externos sem base, controles e avaliação apropriados.

Dados pseudonimizados continuam sendo dados pessoais quando a pessoa pode ser reidentificada por meios razoáveis. Um relatório agregado também precisa ser testado contra risco de inferência.

## 6. Regras de qualidade e confiança

Cada indicador comercial deverá registrar:
- período coberto;
- região e cobertura geográfica;
- número e tipo de observações, quando divulgar isso não criar risco de identificação;
- fonte e método de coleta;
- data/hora da atualização;
- regras de limpeza e deduplicação;
- limitações, vieses e dados ausentes;
- nível de confiança e critérios usados.

Não afirmar cobertura total de usuários, representatividade de mercado ou atualização em tempo real sem evidência. Não fabricar compras, usuários, preços, receita ou tendências.

## 7. Princípios de implementação

- Primeiro consolidar o JustPay Manager como centro administrativo integrado e privado.
- Construir o JustPay AI como produto separado para o consumidor, com experiência simples e confiável.
- Compartilhar serviços de backend e inteligência apenas onde fizer sentido, mantendo autorização e separação de dados.
- Tratar leitura visual de produtos, OCR de cupons, mapa de preços e relatórios comerciais como funções que exigem testes de campo, fontes confiáveis e métricas de precisão.
- Fazer entregas incrementais: protótipo, testes controlados, validação de precisão, piloto e expansão.
- Nenhuma análise deve ser apresentada como certeza quando for uma estimativa da IA.

## 8. Ideias adicionais recomendadas para avaliação

1. **Modo de compra offline:** permitir registrar itens sem conexão e sincronizar depois, mostrando quando os preços estão desatualizados.
2. **Confirmação por código de barras:** oferecer leitura de código de barras como alternativa rápida e verificável à visão computacional.
3. **Comparação por unidade:** normalizar R$/kg, R$/L e R$/unidade para comparações justas.
4. **Histórico pessoal privado:** oferecer ao consumidor controle do próprio orçamento e histórico, separado dos conjuntos comerciais agregados.
5. **Painel de confiabilidade:** exibir cobertura e atualização de cada preço e permitir reportar erro.
6. **Detecção de duplicidade e fraude de contribuição:** validar submissões repetidas, preços impossíveis e imagens inconsistentes.
7. **Simulação de orçamento:** sugerir substituições mais econômicas, sem favorecer patrocinadores de forma oculta; conteúdo patrocinado deve ser identificado.
8. **Acessibilidade:** interface com contraste, fontes ajustáveis, leitor de tela e alertas que não dependam apenas de cor.

## 9. Limites do que está definido versus o que ainda precisa ser construído

Este documento registra a visão e os requisitos de produto aprovados pelo proprietário. Não significa que todas as funções estejam implementadas.

As capacidades de leitura automática de gôndola, reconhecimento de cupons, mapa com preços atualizados, inteligência comercial e monetização dependem de desenvolvimento, fontes de dados, integração, testes de precisão, segurança, avaliação jurídica e validação com usuários e parceiros.

O sistema atual ainda está em pré-lançamento. Métricas reais de consumo, cobertura, receitas comerciais e tendências só poderão ser apresentadas depois que houver dados legítimos, suficientes e validados.
