package com.mecenas.web.dto;

import java.util.LinkedHashMap;
import java.util.Map;

/** Preferencias de notificacao por e-mail (JSON snake_case, padrao true). */
public record EmailNotificationPreferences(
        Boolean emailNewMessage,
        Boolean emailDonationReceived,
        Boolean emailCampaignMilestone,
        Boolean emailCampaignUpdate,
        Boolean emailLiveReminder,
        Boolean emailNewOffer,
        Boolean emailNewSponsor) {

    private static boolean orTrue(Boolean value) {
        return value == null || value;
    }

    public Map<String, Boolean> toMap() {
        Map<String, Boolean> m = new LinkedHashMap<>();
        m.put("email_new_message", orTrue(emailNewMessage));
        m.put("email_donation_received", orTrue(emailDonationReceived));
        m.put("email_campaign_milestone", orTrue(emailCampaignMilestone));
        m.put("email_campaign_update", orTrue(emailCampaignUpdate));
        m.put("email_live_reminder", orTrue(emailLiveReminder));
        m.put("email_new_offer", orTrue(emailNewOffer));
        m.put("email_new_sponsor", orTrue(emailNewSponsor));
        return m;
    }
}
