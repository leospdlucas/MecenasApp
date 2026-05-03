"""
Email Service Module for Mecenas Platform
Uses Resend for transactional emails
"""
import os
import asyncio
import logging
from typing import Optional, List
from dotenv import load_dotenv

load_dotenv()

import resend

# Configure Resend
resend.api_key = os.environ.get('RESEND_API_KEY', '')
SENDER_EMAIL = os.environ.get('SENDER_EMAIL', 'onboarding@resend.dev')

logger = logging.getLogger(__name__)

# Email Templates
def get_base_template(content: str, title: str = "Mecenas") -> str:
    """Base HTML template for emails"""
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{title}</title>
    </head>
    <body style="margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f3f4f6;">
        <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f3f4f6; padding: 20px;">
            <tr>
                <td align="center">
                    <table width="600" cellpadding="0" cellspacing="0" style="background-color: #ffffff; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);">
                        <!-- Header -->
                        <tr>
                            <td style="background: linear-gradient(135deg, #7c3aed 0%, #2563eb 100%); padding: 30px; text-align: center;">
                                <h1 style="color: #ffffff; margin: 0; font-size: 28px;">Mecenas</h1>
                                <p style="color: #e0e7ff; margin: 5px 0 0 0; font-size: 14px;">Plataforma de Apoio Cultural</p>
                            </td>
                        </tr>
                        <!-- Content -->
                        <tr>
                            <td style="padding: 30px;">
                                {content}
                            </td>
                        </tr>
                        <!-- Footer -->
                        <tr>
                            <td style="background-color: #f9fafb; padding: 20px; text-align: center; border-top: 1px solid #e5e7eb;">
                                <p style="color: #6b7280; font-size: 12px; margin: 0;">
                                    © 2025 Mecenas. Todos os direitos reservados.
                                </p>
                                <p style="color: #9ca3af; font-size: 11px; margin: 10px 0 0 0;">
                                    Você recebeu este email porque está cadastrado na plataforma Mecenas.
                                </p>
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """


async def send_email(
    to_email: str,
    subject: str,
    html_content: str,
    from_email: Optional[str] = None
) -> dict:
    """
    Send an email using Resend (async, non-blocking)
    
    Args:
        to_email: Recipient email address
        subject: Email subject
        html_content: HTML content of the email
        from_email: Sender email (optional, uses default)
    
    Returns:
        dict with status and email_id
    """
    if not resend.api_key:
        logger.warning("Resend API key not configured, skipping email")
        return {"status": "skipped", "message": "Email service not configured"}
    
    params = {
        "from": from_email or SENDER_EMAIL,
        "to": [to_email],
        "subject": subject,
        "html": html_content
    }
    
    try:
        # Run sync SDK in thread to keep FastAPI non-blocking
        email = await asyncio.to_thread(resend.Emails.send, params)
        logger.info(f"Email sent to {to_email}: {email.get('id')}")
        return {
            "status": "success",
            "message": f"Email sent to {to_email}",
            "email_id": email.get("id")
        }
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {str(e)}")
        return {
            "status": "error",
            "message": str(e)
        }


async def send_welcome_email(user_email: str, user_name: str = "Usuário") -> dict:
    """Send welcome email to new user"""
    content = f"""
    <h2 style="color: #1f2937; margin: 0 0 20px 0;">Bem-vindo ao Mecenas, {user_name}! 🎉</h2>
    <p style="color: #4b5563; line-height: 1.6;">
        Estamos muito felizes em ter você conosco! O Mecenas é uma plataforma que conecta 
        criadores culturais com apoiadores e patrocinadores.
    </p>
    <p style="color: #4b5563; line-height: 1.6;">
        Aqui você pode:
    </p>
    <ul style="color: #4b5563; line-height: 1.8;">
        <li>Descobrir projetos culturais incríveis</li>
        <li>Apoiar artistas e criadores</li>
        <li>Conectar-se com parceiros</li>
        <li>Acompanhar campanhas de financiamento</li>
    </ul>
    <div style="text-align: center; margin: 30px 0;">
        <a href="https://mecenas.app" style="background: linear-gradient(135deg, #7c3aed 0%, #2563eb 100%); color: #ffffff; padding: 12px 30px; text-decoration: none; border-radius: 6px; font-weight: 600;">
            Explorar Projetos
        </a>
    </div>
    """
    
    return await send_email(
        to_email=user_email,
        subject="Bem-vindo ao Mecenas! 🎨",
        html_content=get_base_template(content, "Bem-vindo ao Mecenas")
    )


async def send_new_message_notification(
    to_email: str,
    sender_name: str,
    message_preview: str,
    work_title: Optional[str] = None
) -> dict:
    """Send notification about new message"""
    work_info = f"<p style='color: #6b7280; font-size: 14px;'>Relacionado à obra: <strong>{work_title}</strong></p>" if work_title else ""
    
    content = f"""
    <h2 style="color: #1f2937; margin: 0 0 20px 0;">Nova mensagem! 💬</h2>
    <p style="color: #4b5563; line-height: 1.6;">
        Você recebeu uma nova mensagem de <strong>{sender_name}</strong>:
    </p>
    <div style="background-color: #f3f4f6; padding: 15px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #7c3aed;">
        <p style="color: #374151; margin: 0; font-style: italic;">
            "{message_preview[:200]}{'...' if len(message_preview) > 200 else ''}"
        </p>
    </div>
    {work_info}
    <div style="text-align: center; margin: 30px 0;">
        <a href="https://mecenas.app/chat" style="background: linear-gradient(135deg, #7c3aed 0%, #2563eb 100%); color: #ffffff; padding: 12px 30px; text-decoration: none; border-radius: 6px; font-weight: 600;">
            Responder Mensagem
        </a>
    </div>
    """
    
    return await send_email(
        to_email=to_email,
        subject=f"Nova mensagem de {sender_name} | Mecenas",
        html_content=get_base_template(content, "Nova Mensagem")
    )


async def send_donation_received_notification(
    to_email: str,
    donor_name: str,
    amount_brl: int,
    work_title: str,
    campaign_progress: int
) -> dict:
    """Send notification to author about new donation"""
    amount_formatted = f"R$ {amount_brl / 100:.2f}"
    
    content = f"""
    <h2 style="color: #1f2937; margin: 0 0 20px 0;">Nova doação recebida! 🎉</h2>
    <p style="color: #4b5563; line-height: 1.6;">
        Ótimas notícias! <strong>{donor_name}</strong> fez uma doação para sua obra.
    </p>
    <div style="background-color: #ecfdf5; padding: 20px; border-radius: 8px; margin: 20px 0; text-align: center;">
        <p style="color: #059669; font-size: 32px; font-weight: bold; margin: 0;">
            {amount_formatted}
        </p>
        <p style="color: #047857; margin: 10px 0 0 0;">
            para "{work_title}"
        </p>
    </div>
    <div style="background-color: #f3f4f6; padding: 15px; border-radius: 8px; margin: 20px 0;">
        <p style="color: #4b5563; margin: 0 0 10px 0;">Progresso da campanha:</p>
        <div style="background-color: #e5e7eb; border-radius: 4px; height: 20px; overflow: hidden;">
            <div style="background: linear-gradient(90deg, #7c3aed 0%, #2563eb 100%); height: 100%; width: {min(campaign_progress, 100)}%;"></div>
        </div>
        <p style="color: #6b7280; font-size: 14px; margin: 10px 0 0 0; text-align: right;">
            {campaign_progress}% da meta
        </p>
    </div>
    <div style="text-align: center; margin: 30px 0;">
        <a href="https://mecenas.app/author/dashboard" style="background: linear-gradient(135deg, #7c3aed 0%, #2563eb 100%); color: #ffffff; padding: 12px 30px; text-decoration: none; border-radius: 6px; font-weight: 600;">
            Ver Dashboard
        </a>
    </div>
    """
    
    return await send_email(
        to_email=to_email,
        subject=f"💰 Nova doação: {amount_formatted} para {work_title}",
        html_content=get_base_template(content, "Nova Doação")
    )


async def send_campaign_milestone_notification(
    to_email: str,
    work_title: str,
    milestone: int,  # percentage (25, 50, 75, 100)
    raised_brl: int,
    goal_brl: int
) -> dict:
    """Send notification about campaign milestone"""
    raised_formatted = f"R$ {raised_brl / 100:.2f}"
    goal_formatted = f"R$ {goal_brl / 100:.2f}"
    
    emoji = "🎯" if milestone < 100 else "🏆"
    message = f"Sua campanha atingiu {milestone}% da meta!" if milestone < 100 else "Parabéns! Sua campanha atingiu 100% da meta!"
    
    content = f"""
    <h2 style="color: #1f2937; margin: 0 0 20px 0;">{emoji} {message}</h2>
    <div style="text-align: center; margin: 30px 0;">
        <p style="color: #7c3aed; font-size: 48px; font-weight: bold; margin: 0;">
            {milestone}%
        </p>
        <p style="color: #4b5563; margin: 10px 0;">
            {raised_formatted} de {goal_formatted}
        </p>
        <p style="color: #6b7280; font-size: 14px;">
            para "{work_title}"
        </p>
    </div>
    <div style="background-color: #f3f4f6; padding: 15px; border-radius: 8px; margin: 20px 0;">
        <div style="background-color: #e5e7eb; border-radius: 4px; height: 24px; overflow: hidden;">
            <div style="background: linear-gradient(90deg, #7c3aed 0%, #2563eb 100%); height: 100%; width: {min(milestone, 100)}%;"></div>
        </div>
    </div>
    <div style="text-align: center; margin: 30px 0;">
        <a href="https://mecenas.app/author/dashboard" style="background: linear-gradient(135deg, #7c3aed 0%, #2563eb 100%); color: #ffffff; padding: 12px 30px; text-decoration: none; border-radius: 6px; font-weight: 600;">
            Ver Campanha
        </a>
    </div>
    """
    
    return await send_email(
        to_email=to_email,
        subject=f"{emoji} Campanha atingiu {milestone}%: {work_title}",
        html_content=get_base_template(content, "Marco da Campanha")
    )


async def send_live_reminder(
    to_email: str,
    live_title: str,
    author_name: str,
    scheduled_at: str,
    live_link: str
) -> dict:
    """Send reminder about upcoming live"""
    content = f"""
    <h2 style="color: #1f2937; margin: 0 0 20px 0;">🔴 Live começando em breve!</h2>
    <p style="color: #4b5563; line-height: 1.6;">
        A live que você se inscreveu está quase começando!
    </p>
    <div style="background-color: #fef2f2; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #ef4444;">
        <h3 style="color: #1f2937; margin: 0 0 10px 0;">{live_title}</h3>
        <p style="color: #4b5563; margin: 0;">
            Por: <strong>{author_name}</strong>
        </p>
        <p style="color: #6b7280; margin: 10px 0 0 0;">
            📅 {scheduled_at}
        </p>
    </div>
    <div style="text-align: center; margin: 30px 0;">
        <a href="{live_link}" style="background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%); color: #ffffff; padding: 12px 30px; text-decoration: none; border-radius: 6px; font-weight: 600;">
            Assistir Live
        </a>
    </div>
    """
    
    return await send_email(
        to_email=to_email,
        subject=f"🔴 Live em breve: {live_title}",
        html_content=get_base_template(content, "Lembrete de Live")
    )


async def send_new_offer_notification(
    to_email: str,
    partner_name: str,
    work_title: str,
    offer_value_brl: int
) -> dict:
    """Send notification to author about new partner offer"""
    value_formatted = f"R$ {offer_value_brl / 100:.2f}"
    
    content = f"""
    <h2 style="color: #1f2937; margin: 0 0 20px 0;">Nova proposta de parceria! 🤝</h2>
    <p style="color: #4b5563; line-height: 1.6;">
        Você recebeu uma nova proposta de parceria para sua obra!
    </p>
    <div style="background-color: #eff6ff; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #2563eb;">
        <p style="color: #1e40af; margin: 0 0 10px 0;">
            <strong>{partner_name}</strong> quer apoiar:
        </p>
        <p style="color: #1f2937; font-size: 18px; margin: 0;">
            "{work_title}"
        </p>
        <p style="color: #059669; font-size: 24px; font-weight: bold; margin: 15px 0 0 0;">
            {value_formatted}
        </p>
    </div>
    <div style="text-align: center; margin: 30px 0;">
        <a href="https://mecenas.app/author/dashboard" style="background: linear-gradient(135deg, #7c3aed 0%, #2563eb 100%); color: #ffffff; padding: 12px 30px; text-decoration: none; border-radius: 6px; font-weight: 600;">
            Ver Proposta
        </a>
    </div>
    """
    
    return await send_email(
        to_email=to_email,
        subject=f"🤝 Nova proposta: {value_formatted} para {work_title}",
        html_content=get_base_template(content, "Nova Proposta")
    )



async def send_campaign_update_notification(
    to_email: str,
    author_name: str,
    update_title: str,
    work_title: str,
    work_id: str,
) -> dict:
    """Notifica apoiador sobre nova atualização publicada pelo autor."""
    content = f"""
    <h2 style="color: #1f2937; margin: 0 0 20px 0;">Nova atualização! 📣</h2>
    <p style="color: #4b5563; line-height: 1.6;">
        <strong>{author_name}</strong> publicou uma nova atualização na campanha
        de <strong>"{work_title}"</strong>:
    </p>
    <div style="background-color: #f3f4f6; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #7c3aed;">
        <h3 style="color: #7c3aed; margin: 0 0 8px 0;">{update_title}</h3>
        <p style="color: #6b7280; font-size: 14px; margin: 0;">Acesse o projeto para ler a atualização completa.</p>
    </div>
    <div style="text-align: center; margin: 30px 0;">
        <a href="https://mecenas.app/works/{work_id}?tab=updates"
           style="background: linear-gradient(135deg, #7c3aed 0%, #2563eb 100%); color: #ffffff; padding: 12px 30px; text-decoration: none; border-radius: 6px; font-weight: 600;">
            Ver Atualização
        </a>
    </div>
    <p style="color: #9ca3af; font-size: 13px; text-align: center; margin-top: 20px;">
        Você recebeu este e-mail porque apoiou esta campanha no Mecenas.
    </p>
    """

    return await send_email(
        to_email=to_email,
        subject=f"📣 Nova atualização: {update_title}",
        html_content=get_base_template(content, "Nova Atualização")
    )
