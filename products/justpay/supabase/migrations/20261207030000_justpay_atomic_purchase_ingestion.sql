-- Atomic, consent-aware and idempotent consumer purchase ingestion.
-- Receipt fingerprints are scoped to a consumer; raw receipt contents are never stored here.

create unique index if not exists justpay_purchase_events_user_receipt_fingerprint_uidx
on public.justpay_purchase_events (user_id, receipt_fingerprint)
where receipt_fingerprint is not null;

create or replace function public.justpay_record_consumer_purchase(
  p_user_id uuid,
  p_store_id uuid,
  p_occurred_at timestamptz,
  p_source text,
  p_total_amount numeric,
  p_receipt_fingerprint text,
  p_sharing_scope text,
  p_consent_version text,
  p_items jsonb
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_event_id uuid;
  v_inserted boolean := false;
  v_status text := 'pending';
  v_items_total numeric(14,2);
  v_mismatch boolean := false;
begin
  if p_user_id is null or p_occurred_at is null then
    raise exception 'user_id e occurred_at são obrigatórios' using errcode = '22023';
  end if;
  if p_source not in ('receipt','manual','barcode') then
    raise exception 'source inválida' using errcode = '22023';
  end if;
  if p_sharing_scope not in ('aggregate','detailed') then
    raise exception 'sharing_scope inválido' using errcode = '22023';
  end if;
  if p_source = 'receipt' and (p_receipt_fingerprint is null or length(trim(p_receipt_fingerprint)) < 32) then
    raise exception 'recibo exige fingerprint SHA-256 ou equivalente (mínimo 32 caracteres)' using errcode = '22023';
  end if;
  if p_receipt_fingerprint is not null and length(p_receipt_fingerprint) > 128 then
    raise exception 'fingerprint excede 128 caracteres' using errcode = '22023';
  end if;
  if jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) < 1 or jsonb_array_length(p_items) > 100 then
    raise exception 'a compra deve conter entre 1 e 100 itens' using errcode = '22023';
  end if;
  if not exists (
    select 1 from public.justpay_user_consents c
    where c.user_id = p_user_id
      and c.aggregate_analytics = true
      and c.revoked_at is null
      and c.consent_version = p_consent_version
      and (p_sharing_scope <> 'detailed' or c.detailed_analytics = true)
  ) then
    raise exception 'consentimento ausente, revogado ou incompatível' using errcode = '42501';
  end if;
  if p_store_id is not null and not exists (
    select 1 from public.justpay_stores s
    where s.id = p_store_id and s.active = true and s.verification_status = 'verified'
  ) then
    raise exception 'supermercado não verificado ou inativo' using errcode = '22023';
  end if;

  select coalesce(round(sum(x.line_total),2),0),
         coalesce(bool_or(abs(x.line_total - round(x.quantity * x.unit_price,2)) > 0.02),false)
    into v_items_total, v_mismatch
  from jsonb_to_recordset(p_items) as x(
    product_id uuid, product_name text, category text,
    quantity numeric, unit text, unit_price numeric, line_total numeric
  );

  if exists (
    select 1 from jsonb_to_recordset(p_items) as x(
      product_id uuid, product_name text, category text,
      quantity numeric, unit text, unit_price numeric, line_total numeric
    )
    where x.product_name is null or length(trim(x.product_name)) not between 1 and 160
       or x.quantity is null or x.quantity <= 0
       or x.unit_price is null or x.unit_price < 0
       or x.line_total is null or x.line_total < 0
  ) then
    raise exception 'há item com campos ou valores inválidos' using errcode = '22023';
  end if;

  if p_total_amount is not null and abs(p_total_amount - v_items_total) > 0.02 then
    v_mismatch := true;
  end if;
  if v_mismatch then
    v_status := 'needs_review';
  end if;

  insert into public.justpay_purchase_events (
    user_id, store_id, occurred_at, source, currency, total_amount,
    receipt_fingerprint, sharing_scope, consent_version, validation_status
  ) values (
    p_user_id, p_store_id, p_occurred_at, p_source, 'BRL', p_total_amount,
    nullif(trim(p_receipt_fingerprint),''), p_sharing_scope, p_consent_version, v_status
  )
  on conflict (user_id, receipt_fingerprint)
  where receipt_fingerprint is not null
  do nothing
  returning id into v_event_id;

  v_inserted := v_event_id is not null;

  if not v_inserted and p_receipt_fingerprint is not null then
    select e.id into v_event_id
    from public.justpay_purchase_events e
    where e.user_id = p_user_id
      and e.receipt_fingerprint = trim(p_receipt_fingerprint)
    limit 1;
    return jsonb_build_object(
      'event_id', v_event_id, 'duplicate', true,
      'validation_status', 'existing', 'items_received', 0
    );
  end if;

  insert into public.justpay_purchase_items (
    event_id, product_id, product_name_snapshot, category_snapshot,
    quantity, unit, unit_price, line_total
  )
  select v_event_id, x.product_id, trim(x.product_name),
         coalesce(nullif(trim(x.category),''),'Geral'),
         x.quantity, coalesce(nullif(trim(x.unit),''),'un'),
         x.unit_price, x.line_total
  from jsonb_to_recordset(p_items) as x(
    product_id uuid, product_name text, category text,
    quantity numeric, unit text, unit_price numeric, line_total numeric
  );

  return jsonb_build_object(
    'event_id', v_event_id, 'duplicate', false,
    'validation_status', v_status,
    'items_received', jsonb_array_length(p_items)
  );
end;
$$;

revoke all on function public.justpay_record_consumer_purchase(uuid,uuid,timestamptz,text,numeric,text,text,text,jsonb) from public, anon, authenticated;
grant execute on function public.justpay_record_consumer_purchase(uuid,uuid,timestamptz,text,numeric,text,text,text,jsonb) to service_role;
