package com.mecenas.domain;

/** Tipos de notificacao; os valores gravados/serializados sao lowercase, como no Python. */
public enum NotificationType {
    NEW_MESSAGE("new_message"),
    CAMPAIGN_MILESTONE("campaign_milestone"),
    NEW_OFFER("new_offer"),
    ACCESS_GRANTED("access_granted"),
    CAMPAIGN_SUCCESS("campaign_success"),
    NEW_FOLLOWER("new_follower"),
    NEW_CAMPAIGN("new_campaign"),
    ACHIEVEMENT_UNLOCKED("achievement_unlocked"),
    LEVEL_UP("level_up"),
    LIVE_SCHEDULED("live_scheduled"),
    KYC_APPROVED("kyc_approved"),
    KYC_REJECTED("kyc_rejected"),
    NEW_SPONSOR("new_sponsor"),
    SPONSORSHIP_PAYMENT("sponsorship_payment"),
    SPONSORSHIP_CANCELED("sponsorship_canceled");

    private final String value;

    NotificationType(String value) {
        this.value = value;
    }

    public String value() {
        return value;
    }
}
