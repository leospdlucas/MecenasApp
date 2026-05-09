"""Sponsorships - Padrinho do Artista (assinaturas mensais via Stripe)"""
import os
import logging
from datetime import datetime, timezone
from typing import Optional

import stripe
from fastapi import APIRouter, HTTPException, Depends, Request

from database import db
from models import (
    User, Role,
    SponsorshipTier, SponsorshipTierCreate, SponsorshipTierEdit,
    Sponsorship, SponsorshipStatus, SponsorshipPayment,
    SponsorshipCheckoutRequest,
)
from helpers import (
    serialize_datetime, deserialize_datetime,
    get_current_user, create_notification,
)

logger = logging.getLogger(__name__)
router = APIRouter()
stripe.api_key = os.environ.get("STRIPE_SECRET_KEY") or os.environ.get("STRIPE_API_KEY")

# Modo DEV: chave mockada da Emergent não suporta Subscriptions reais.
# Detectamos e simulamos o fluxo (price/subscription IDs fake) para validar UI.
STRIPE_DEV_MODE = (stripe.api_key or "").startswith("sk_test_emergent")


# ============== TIER MANAGEMENT (autor) ==============
@router.post(
    "/me/tiers",
    status_code=201,
    tags=["Patronagem"],
    summary="Criar Tier de Patronagem",
    description="Autor cria um nível mensal de patronagem (gera Stripe Price recorrente)"
)
async def create_tier(
    payload: SponsorshipTierCreate,
    user: Optional[User] = Depends(get_current_user)
):
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")
    if Role.AUTHOR not in user.roles:
        raise HTTPException(status_code=403, detail="Apenas autores podem criar tiers")
    if payload.price_brl_monthly < 500:
        raise HTTPException(status_code=400, detail="Valor mínimo do tier é R$ 5,00 (500 centavos)")
    if not payload.name.strip() or not payload.description.strip():
        raise HTTPException(status_code=400, detail="Nome e descrição são obrigatórios")

    tier = SponsorshipTier(
        author_id=user.id,
        name=payload.name.strip(),
        price_brl_monthly=payload.price_brl_monthly,
        description=payload.description.strip(),
        perks=payload.perks,
        sort_order=payload.sort_order,
    )

    # Cria Price recorrente no Stripe
    if STRIPE_DEV_MODE:
        # Simula Price ID em modo dev (sem chamar Stripe real)
        tier.stripe_price_id = f"price_dev_{tier.id[:12]}"
    else:
        try:
            price = stripe.Price.create(
                unit_amount=payload.price_brl_monthly,
                currency="brl",
                recurring={"interval": "month"},
                product_data={"name": f"Patronagem: {tier.name}"},
                metadata={"tier_id": tier.id, "author_id": user.id},
            )
            tier.stripe_price_id = price.id
        except stripe.error.StripeError as e:
            logger.error(f"Stripe Price.create failed: {e}")
            raise HTTPException(status_code=502, detail="Erro ao criar tier no Stripe")

    doc = serialize_datetime(tier.model_dump())
    await db.sponsorship_tiers.insert_one(doc)
    doc.pop("_id", None)
    return deserialize_datetime(doc, ["created_at"])


@router.get(
    "/authors/{author_id}/tiers",
    tags=["Patronagem"],
    summary="Listar Tiers de um Autor",
)
async def list_author_tiers(author_id: str):
    """Lista pública de tiers ativos do autor (ordem por sort_order, depois preço)."""
    tiers = await db.sponsorship_tiers.find(
        {"author_id": author_id, "is_active": True},
        {"_id": 0}
    ).sort([("sort_order", 1), ("price_brl_monthly", 1)]).to_list(100)
    return [deserialize_datetime(t, ["created_at"]) for t in tiers]


@router.patch(
    "/me/tiers/{tier_id}",
    tags=["Patronagem"],
    summary="Editar Tier",
)
async def edit_tier(
    tier_id: str,
    payload: SponsorshipTierEdit,
    user: Optional[User] = Depends(get_current_user)
):
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")
    tier = await db.sponsorship_tiers.find_one({"id": tier_id}, {"_id": 0})
    if not tier:
        raise HTTPException(status_code=404, detail="Tier não encontrado")
    if tier["author_id"] != user.id:
        raise HTTPException(status_code=403, detail="Apenas o autor pode editar")

    changes = payload.model_dump(exclude_none=True)
    if not changes:
        return {"ok": True}
    await db.sponsorship_tiers.update_one({"id": tier_id}, {"$set": changes})
    return {"ok": True, "updated_fields": list(changes.keys())}


@router.delete(
    "/me/tiers/{tier_id}",
    tags=["Patronagem"],
    summary="Desativar Tier",
    description="Desativa o tier (não deleta para preservar histórico). Padrinhos ativos continuam até o fim do ciclo."
)
async def deactivate_tier(
    tier_id: str,
    user: Optional[User] = Depends(get_current_user)
):
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")
    tier = await db.sponsorship_tiers.find_one({"id": tier_id}, {"_id": 0})
    if not tier:
        raise HTTPException(status_code=404, detail="Tier não encontrado")
    if tier["author_id"] != user.id:
        raise HTTPException(status_code=403, detail="Apenas o autor pode desativar")

    await db.sponsorship_tiers.update_one({"id": tier_id}, {"$set": {"is_active": False}})

    # Cancela patronagens ativas que dependem deste tier
    active_subs = await db.sponsorships.find(
        {"tier_id": tier_id, "status": SponsorshipStatus.ACTIVE.value},
        {"_id": 0, "id": 1, "stripe_subscription_id": 1}
    ).to_list(1000)
    canceled = 0
    for sub in active_subs:
        if sub.get("stripe_subscription_id") and not STRIPE_DEV_MODE:
            try:
                stripe.Subscription.modify(
                    sub["stripe_subscription_id"], cancel_at_period_end=True
                )
            except stripe.error.StripeError as e:
                logger.error(f"Stripe cancel on tier deactivation failed: {e}")
        await db.sponsorships.update_one(
            {"id": sub["id"]},
            {"$set": {
                "status": SponsorshipStatus.CANCELED.value,
                "canceled_at": datetime.now(timezone.utc).isoformat(),
            }}
        )
        canceled += 1

    return {"ok": True, "canceled_sponsorships": canceled}


# ============== SPONSORSHIP CHECKOUT ==============
async def _get_or_create_stripe_customer(user: User) -> str:
    """Cria Customer no Stripe lazy (apenas no 1º checkout)."""
    user_doc = await db.users.find_one({"id": user.id}, {"_id": 0, "stripe_customer_id": 1, "email": 1, "full_name": 1})
    if user_doc and user_doc.get("stripe_customer_id"):
        return user_doc["stripe_customer_id"]

    if STRIPE_DEV_MODE:
        customer_id = f"cus_dev_{user.id[:12]}"
    else:
        customer = stripe.Customer.create(
            email=user.email,
            name=user_doc.get("full_name") if user_doc else None,
            metadata={"user_id": user.id},
        )
        customer_id = customer.id

    await db.users.update_one({"id": user.id}, {"$set": {"stripe_customer_id": customer_id}})
    return customer_id


async def _validate_checkout_payload(payload: SponsorshipCheckoutRequest, user: User) -> dict:
    """Valida payload e retorna o tier."""
    tier = await db.sponsorship_tiers.find_one(
        {"id": payload.tier_id, "is_active": True}, {"_id": 0}
    )
    if not tier:
        raise HTTPException(status_code=404, detail="Tier não encontrado")
    if not tier.get("stripe_price_id"):
        raise HTTPException(status_code=400, detail="Tier sem preço no Stripe")
    if tier["author_id"] == user.id:
        raise HTTPException(status_code=400, detail="Você não pode patrocinar a si mesmo")

    if payload.campaign_id:
        campaign = await db.campaigns.find_one({"id": payload.campaign_id}, {"_id": 0, "work_id": 1})
        if not campaign:
            raise HTTPException(status_code=404, detail="Campanha não encontrada")
        work = await db.works.find_one({"id": campaign["work_id"]}, {"_id": 0, "author_id": 1})
        if not work or work.get("author_id") != tier["author_id"]:
            raise HTTPException(status_code=400, detail="Campanha não pertence a este autor")
    return tier


async def _activate_sponsorship_dev_mode(sponsorship: Sponsorship, tier: dict, user: User, success_url: str) -> dict:
    """Em STRIPE_DEV_MODE: ativa imediatamente, notifica autor, converte referral."""
    fake_sub_id = f"sub_dev_{sponsorship.id[:12]}"
    from datetime import timedelta
    period_end = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
    await db.sponsorships.update_one(
        {"id": sponsorship.id},
        {"$set": {
            "stripe_subscription_id": fake_sub_id,
            "status": SponsorshipStatus.ACTIVE.value,
            "current_period_end": period_end,
        }}
    )

    sponsor_doc = await db.users.find_one({"id": user.id}, {"_id": 0, "name": 1, "full_name": 1})
    sponsor_name = (
        sponsor_doc.get("full_name") or sponsor_doc.get("name") or user.email.split("@")[0]
    ) if sponsor_doc else "Um apoiador"

    await create_notification(
        user_id=tier["author_id"],
        notification_type="new_sponsor",
        title="Novo padrinho! 🎉",
        message=f"{sponsor_name} começou a apoiar você mensalmente",
        link="/dashboard/my-patrons",
        data={"sponsorship_id": sponsorship.id},
    )

    await _try_convert_referral_on_sponsorship(user.id, sponsorship.id, tier["price_brl_monthly"])

    return {
        "url": f"{success_url}&dev=1",
        "session_id": fake_sub_id,
        "sponsorship_id": sponsorship.id,
        "dev_mode": True,
    }


async def _try_convert_referral_on_sponsorship(user_id: str, sponsorship_id: str, amount: int) -> None:
    """Converte referral se for 1ª 'doação' do sponsor (nenhum pledge prévio + esta primeira sponsorship)."""
    try:
        from routes.referrals import convert_referral_on_first_donation
        prior_paid = await db.pledges.count_documents({"user_id": user_id, "status": "PAID"})
        prior_sponsor = await db.sponsorships.count_documents(
            {"sponsor_id": user_id, "status": SponsorshipStatus.ACTIVE.value}
        )
        if prior_paid == 0 and prior_sponsor == 1:
            await convert_referral_on_first_donation(
                donor_user_id=user_id,
                pledge_id=f"sponsorship:{sponsorship_id}",
                amount_brl=amount,
            )
    except Exception as e:
        logger.warning(f"Failed to convert referral on sponsorship: {e}")


async def _create_stripe_checkout_session(
    sponsorship: Sponsorship, tier: dict, customer_id: str, payload: SponsorshipCheckoutRequest,
    success_url: str, cancel_url: str, user_id: str
) -> dict:
    """Cria Checkout Session real no Stripe."""
    try:
        session = stripe.checkout.Session.create(
            mode="subscription",
            customer=customer_id,
            line_items=[{"price": tier["stripe_price_id"], "quantity": 1}],
            success_url=success_url,
            cancel_url=cancel_url,
            metadata={
                "sponsorship_id": sponsorship.id,
                "sponsor_id": user_id,
                "author_id": tier["author_id"],
                "tier_id": tier["id"],
                "campaign_id": payload.campaign_id or "",
            },
        )
    except stripe.error.StripeError as e:
        logger.error(f"Stripe checkout failed: {e}")
        raise HTTPException(status_code=502, detail="Erro ao criar checkout no Stripe")

    await db.sponsorships.update_one(
        {"id": sponsorship.id},
        {"$set": {"stripe_checkout_session_id": session.id}}
    )
    return {"url": session.url, "session_id": session.id, "sponsorship_id": sponsorship.id}


@router.post(
    "/sponsorships/checkout",
    tags=["Patronagem"],
    summary="Iniciar Checkout de Patronagem",
    description="Sponsor seleciona um tier e inicia checkout Stripe (mode=subscription)"
)
async def create_sponsorship_checkout(
    payload: SponsorshipCheckoutRequest,
    user: Optional[User] = Depends(get_current_user)
):
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")

    tier = await _validate_checkout_payload(payload, user)
    customer_id = await _get_or_create_stripe_customer(user)

    sponsorship = Sponsorship(
        sponsor_id=user.id,
        author_id=tier["author_id"],
        tier_id=tier["id"],
        campaign_id=payload.campaign_id,
        amount_brl_monthly=tier["price_brl_monthly"],
        stripe_customer_id=customer_id,
        status=SponsorshipStatus.INCOMPLETE,
    )
    await db.sponsorships.insert_one(serialize_datetime(sponsorship.model_dump()))

    origin = payload.origin_url.rstrip("/")
    success_url = f"{origin}/dashboard/sponsorships?status=success&sid={sponsorship.id}"
    cancel_url = f"{origin}/dashboard/sponsorships?status=cancel"

    if STRIPE_DEV_MODE:
        return await _activate_sponsorship_dev_mode(sponsorship, tier, user, success_url)

    return await _create_stripe_checkout_session(
        sponsorship, tier, customer_id, payload, success_url, cancel_url, user.id
    )


# ============== SPONSORSHIP MANAGEMENT ==============
async def _hydrate_sponsorship(s: dict) -> dict:
    """Adiciona dados de tier + autor (para frontend)."""
    s = deserialize_datetime(s, ["started_at", "canceled_at", "current_period_end"])
    tier = await db.sponsorship_tiers.find_one({"id": s["tier_id"]}, {"_id": 0, "name": 1, "perks": 1})
    author = await db.users.find_one(
        {"id": s["author_id"]},
        {"_id": 0, "name": 1, "email": 1, "handle": 1, "avatar_url": 1}
    )
    s["tier"] = tier
    s["author"] = author
    return s


@router.get(
    "/sponsorships/me",
    tags=["Patronagem"],
    summary="Minhas Patronagens (sponsor)",
)
async def list_my_sponsorships(user: Optional[User] = Depends(get_current_user)):
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")
    docs = await db.sponsorships.find(
        {"sponsor_id": user.id}, {"_id": 0}
    ).sort("started_at", -1).to_list(100)
    return [await _hydrate_sponsorship(d) for d in docs]


@router.delete(
    "/sponsorships/{sponsorship_id}",
    tags=["Patronagem"],
    summary="Cancelar Patronagem",
    description="Sponsor cancela sua assinatura (cancel_at_period_end no Stripe)"
)
async def cancel_sponsorship(
    sponsorship_id: str,
    user: Optional[User] = Depends(get_current_user)
):
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")
    s = await db.sponsorships.find_one({"id": sponsorship_id}, {"_id": 0})
    if not s:
        raise HTTPException(status_code=404, detail="Patronagem não encontrada")
    if s["sponsor_id"] != user.id:
        raise HTTPException(status_code=403, detail="Apenas o padrinho pode cancelar")
    if s["status"] == SponsorshipStatus.CANCELED.value:
        return {"ok": True, "message": "Já cancelada"}

    if s.get("stripe_subscription_id") and not STRIPE_DEV_MODE:
        try:
            stripe.Subscription.modify(
                s["stripe_subscription_id"],
                cancel_at_period_end=True
            )
        except stripe.error.StripeError as e:
            logger.error(f"Stripe cancel failed: {e}")

    await db.sponsorships.update_one(
        {"id": sponsorship_id},
        {"$set": {
            "status": SponsorshipStatus.CANCELED.value,
            "canceled_at": datetime.now(timezone.utc).isoformat(),
        }}
    )
    return {"ok": True, "message": "Patronagem cancelada (válida até o fim do ciclo)"}


@router.get(
    "/me/sponsors",
    tags=["Patronagem"],
    summary="Meus Padrinhos (autor)",
)
async def list_my_patrons(user: Optional[User] = Depends(get_current_user)):
    """Autor lista quem o apoia mensalmente."""
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")
    if Role.AUTHOR not in user.roles:
        raise HTTPException(status_code=403, detail="Apenas autores podem ver padrinhos")

    docs = await db.sponsorships.find(
        {"author_id": user.id, "status": {"$in": [SponsorshipStatus.ACTIVE.value, SponsorshipStatus.PAST_DUE.value]}},
        {"_id": 0}
    ).sort("started_at", -1).to_list(500)

    result = []
    for s in docs:
        s = deserialize_datetime(s, ["started_at", "canceled_at", "current_period_end"])
        sponsor = await db.users.find_one(
            {"id": s["sponsor_id"]},
            {"_id": 0, "name": 1, "email": 1, "handle": 1, "avatar_url": 1, "reputation_level": 1}
        )
        tier = await db.sponsorship_tiers.find_one({"id": s["tier_id"]}, {"_id": 0, "name": 1})
        s["sponsor"] = sponsor
        s["tier"] = tier
        result.append(s)
    return result


@router.get(
    "/me/sponsorship-stats",
    tags=["Patronagem"],
    summary="Estatísticas de Patronagem (autor)",
)
async def my_sponsorship_stats(user: Optional[User] = Depends(get_current_user)):
    """MRR, total de padrinhos, total recebido."""
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")
    if Role.AUTHOR not in user.roles:
        raise HTTPException(status_code=403, detail="Apenas autores")

    active = await db.sponsorships.find(
        {"author_id": user.id, "status": SponsorshipStatus.ACTIVE.value},
        {"_id": 0, "amount_brl_monthly": 1}
    ).to_list(1000)
    payments = await db.sponsorship_payments.find(
        {"author_id": user.id, "status": "PAID"}, {"_id": 0, "amount_brl": 1}
    ).to_list(10000)

    mrr = sum(s["amount_brl_monthly"] for s in active)
    total = sum(p["amount_brl"] for p in payments)
    return {
        "active_patrons": len(active),
        "mrr_brl": mrr,
        "total_received_brl": total,
        "annual_run_rate_brl": mrr * 12,
    }


# ============== STRIPE WEBHOOK (subscriptions) ==============
async def _handle_subscription_created(session_metadata: dict, subscription: dict):
    """Ao concluir checkout, ativa sponsorship e notifica autor."""
    sponsorship_id = session_metadata.get("sponsorship_id")
    if not sponsorship_id:
        return
    s = await db.sponsorships.find_one({"id": sponsorship_id}, {"_id": 0})
    if not s:
        logger.warning(f"sponsorship {sponsorship_id} not found in webhook")
        return
    if s["status"] == SponsorshipStatus.ACTIVE.value:
        return  # idempotência

    period_end = subscription.get("current_period_end")
    update = {
        "status": SponsorshipStatus.ACTIVE.value,
        "stripe_subscription_id": subscription.get("id"),
    }
    if period_end:
        update["current_period_end"] = datetime.fromtimestamp(period_end, tz=timezone.utc).isoformat()

    await db.sponsorships.update_one({"id": sponsorship_id}, {"$set": update})

    sponsor = await db.users.find_one({"id": s["sponsor_id"]}, {"_id": 0, "name": 1, "email": 1})
    sponsor_name = (sponsor.get("name") if sponsor else None) or "Um apoiador"
    await create_notification(
        user_id=s["author_id"],
        notification_type="new_sponsor",
        title="Novo padrinho! 🎉",
        message=f"{sponsor_name} começou a apoiar você mensalmente",
        link="/dashboard/my-patrons",
        data={"sponsorship_id": sponsorship_id},
    )


async def _handle_invoice_paid(invoice: dict):
    """Registra pagamento mensal recorrente."""
    subscription_id = invoice.get("subscription")
    if not subscription_id:
        return
    s = await db.sponsorships.find_one({"stripe_subscription_id": subscription_id}, {"_id": 0})
    if not s:
        return

    invoice_id = invoice.get("id")
    # idempotência: não duplicar pagamento
    existing = await db.sponsorship_payments.find_one({"stripe_invoice_id": invoice_id}, {"_id": 0})
    if existing:
        return

    amount = invoice.get("amount_paid", 0)
    payment = SponsorshipPayment(
        sponsorship_id=s["id"],
        sponsor_id=s["sponsor_id"],
        author_id=s["author_id"],
        amount_brl=amount,
        stripe_invoice_id=invoice_id,
    )
    await db.sponsorship_payments.insert_one(serialize_datetime(payment.model_dump()))
    await db.sponsorships.update_one(
        {"id": s["id"]},
        {"$inc": {"total_paid_brl": amount}}
    )


async def _handle_subscription_canceled(subscription: dict):
    sub_id = subscription.get("id")
    await db.sponsorships.update_one(
        {"stripe_subscription_id": sub_id},
        {"$set": {
            "status": SponsorshipStatus.CANCELED.value,
            "canceled_at": datetime.now(timezone.utc).isoformat(),
        }}
    )


@router.post(
    "/webhooks/stripe-subscriptions",
    tags=["Patronagem"],
    summary="Webhook Stripe (subscriptions)",
    include_in_schema=False,
)
async def stripe_subscriptions_webhook(request: Request):
    """Handler de webhooks do Stripe para o ciclo de vida de subscriptions."""
    payload = await request.json()
    event_type = payload.get("type")
    obj = payload.get("data", {}).get("object", {})

    if event_type == "checkout.session.completed":
        if obj.get("mode") == "subscription":
            metadata = obj.get("metadata", {}) or {}
            subscription_id = obj.get("subscription")
            if subscription_id:
                try:
                    subscription = stripe.Subscription.retrieve(subscription_id)
                    await _handle_subscription_created(metadata, subscription)
                except stripe.error.StripeError as e:
                    logger.error(f"failed retrieving subscription {subscription_id}: {e}")
    elif event_type == "invoice.paid":
        await _handle_invoice_paid(obj)
    elif event_type in ("customer.subscription.deleted", "customer.subscription.updated"):
        if event_type == "customer.subscription.deleted" or obj.get("status") == "canceled":
            await _handle_subscription_canceled(obj)

    return {"ok": True}
