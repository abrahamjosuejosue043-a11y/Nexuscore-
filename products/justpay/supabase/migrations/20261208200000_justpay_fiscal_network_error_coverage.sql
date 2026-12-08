create or replace view public.justpay_fiscal_extraction_coverage as
select
  uf,
  count(*)::bigint as attempts,
  count(*) filter (where extraction_status = 'SUCESSO')::bigint as success_count,
  count(*) filter (where extraction_status <> 'SUCESSO')::bigint as failure_count,
  case when count(*) = 0 then 0
       else round(100.0 * count(*) filter (where extraction_status = 'SUCESSO') / count(*), 2)
  end as taxa_sucesso_itens,
  count(*) filter (where failure_reason = 'captcha_or_block')::bigint as bloqueio_captcha,
  count(*) filter (where failure_reason = 'layout_unknown')::bigint as layout_desconhecido,
  count(*) filter (where failure_reason = 'timeout')::bigint as timeout_count,
  count(*) filter (where failure_reason = 'network_error')::bigint as network_error_count,
  count(*) filter (where failure_reason = 'total_mismatch')::bigint as total_mismatch,
  max(created_at) as ultima_tentativa
from public.justpay_fiscal_extraction_events
group by uf;

revoke all on public.justpay_fiscal_extraction_coverage from public, anon, authenticated;
grant select on public.justpay_fiscal_extraction_coverage to service_role;
