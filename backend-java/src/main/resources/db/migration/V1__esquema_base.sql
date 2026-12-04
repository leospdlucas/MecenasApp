-- V1 — esquema base do Mecenas (baseline).
-- Gerado a partir do esquema que o Hibernate cria para as entidades em 2026-12-04
-- (pg_dump --schema-only). Produção já tinha esse esquema (criado por ddl-auto):
-- lá o Flyway apenas registra a V1 como baseline e não a executa.
-- Daqui em diante, toda mudança de esquema entra como V2, V3... nesta pasta.

CREATE TABLE public.auth_action_tokens (
    created_at timestamp(6) with time zone,
    expires_at timestamp(6) with time zone,
    used_at timestamp(6) with time zone,
    id character varying(255) NOT NULL,
    token_hash character varying(255),
    type character varying(255),
    user_id character varying(255)
);

CREATE TABLE public.campaign_goals (
    sort_order integer,
    amount_brl bigint NOT NULL,
    created_at timestamp(6) with time zone,
    description character varying(2000),
    campaign_id character varying(255),
    id character varying(255) NOT NULL,
    title character varying(255)
);

CREATE TABLE public.campaign_updates (
    created_at timestamp(6) with time zone,
    content character varying(10000),
    author_id character varying(255),
    campaign_id character varying(255),
    id character varying(255) NOT NULL,
    image_url character varying(255),
    title character varying(255),
    work_id character varying(255)
);

CREATE TABLE public.campaigns (
    decision_window_days integer NOT NULL,
    reading_window_days integer NOT NULL,
    created_at timestamp(6) with time zone,
    deadline_at timestamp(6) with time zone,
    meta_brl bigint NOT NULL,
    min_pledge_brl bigint NOT NULL,
    platform_fee_collected_brl bigint NOT NULL,
    raised_brl bigint NOT NULL,
    id character varying(255) NOT NULL,
    status character varying(255),
    work_id character varying(255),
    faq jsonb,
    perks jsonb,
    CONSTRAINT campaigns_status_check CHECK (((status)::text = ANY ((ARRAY['DRAFT'::character varying, 'ACTIVE'::character varying, 'FUNDED'::character varying, 'FAILED'::character varying])::text[])))
);

CREATE TABLE public.chat_messages (
    read boolean NOT NULL,
    created_at timestamp(6) with time zone,
    message character varying(5000),
    from_user_id character varying(255),
    id character varying(255) NOT NULL,
    to_user_id character varying(255),
    work_id character varying(255)
);

CREATE TABLE public.comment_likes (
    created_at timestamp(6) with time zone,
    comment_id character varying(255),
    id character varying(255) NOT NULL,
    user_id character varying(255)
);

CREATE TABLE public.comments (
    deleted boolean NOT NULL,
    likes integer NOT NULL,
    created_at timestamp(6) with time zone,
    content character varying(5000),
    id character varying(255) NOT NULL,
    user_id character varying(255),
    work_id character varying(255)
);

CREATE TABLE public.demo_access_logs (
    accessed_at timestamp(6) with time zone,
    demo_id character varying(255),
    id character varying(255) NOT NULL,
    ip_address character varying(255),
    user_id character varying(255)
);

CREATE TABLE public.demo_allowed_users (
    demo_id character varying(255) NOT NULL,
    user_id character varying(255)
);

CREATE TABLE public.demos (
    is_public boolean NOT NULL,
    watermark_enabled boolean NOT NULL,
    access_expires_at timestamp(6) with time zone,
    created_at timestamp(6) with time zone,
    file_size bigint NOT NULL,
    file_name character varying(255),
    file_path character varying(255),
    file_type character varying(255),
    id character varying(255) NOT NULL,
    mime_type character varying(255),
    work_id character varying(255)
);

CREATE TABLE public.featured_projects (
    active boolean NOT NULL,
    sort_order integer,
    created_at timestamp(6) with time zone,
    featured_by character varying(255),
    id character varying(255) NOT NULL,
    reason character varying(255),
    work_id character varying(255)
);

CREATE TABLE public.follows (
    created_at timestamp(6) with time zone,
    followed_id character varying(255),
    follower_id character varying(255),
    id character varying(255) NOT NULL
);

CREATE TABLE public.galleries (
    active boolean NOT NULL,
    created_at timestamp(6) with time zone,
    description character varying(2000),
    address character varying(255),
    city character varying(255),
    id character varying(255) NOT NULL,
    name character varying(255),
    owner_id character varying(255),
    phone character varying(255),
    state character varying(255),
    website character varying(255)
);

CREATE TABLE public.gallery_categories (
    category character varying(255),
    gallery_id character varying(255) NOT NULL
);

CREATE TABLE public.gallery_exhibitions (
    created_at timestamp(6) with time zone,
    description character varying(2000),
    author_id character varying(255),
    end_date character varying(255),
    gallery_id character varying(255),
    id character varying(255) NOT NULL,
    start_date character varying(255),
    title character varying(255),
    work_id character varying(255)
);

CREATE TABLE public.live_attendees (
    live_id character varying(255) NOT NULL,
    user_id character varying(255)
);

CREATE TABLE public.lives (
    created_at timestamp(6) with time zone,
    ended_at timestamp(6) with time zone,
    scheduled_at timestamp(6) with time zone,
    description character varying(5000),
    author_id character varying(255),
    id character varying(255) NOT NULL,
    link character varying(255),
    platform character varying(255),
    title character varying(255),
    work_id character varying(255)
);

CREATE TABLE public.notifications (
    read boolean NOT NULL,
    created_at timestamp(6) with time zone,
    message character varying(2000),
    id character varying(255) NOT NULL,
    link character varying(255),
    title character varying(255),
    type character varying(255),
    user_id character varying(255),
    data jsonb
);

CREATE TABLE public.offers (
    created_at timestamp(6) with time zone,
    expira_em timestamp(6) with time zone,
    author_id character varying(255),
    id character varying(255) NOT NULL,
    partner_id character varying(255),
    status character varying(255),
    work_id character varying(255),
    termos jsonb,
    CONSTRAINT offers_status_check CHECK (((status)::text = ANY ((ARRAY['DRAFT'::character varying, 'SENT'::character varying, 'ACCEPTED'::character varying, 'REJECTED'::character varying])::text[])))
);

CREATE TABLE public.pledges (
    author_receives_brl bigint NOT NULL,
    created_at timestamp(6) with time zone,
    platform_fee_brl bigint NOT NULL,
    valor_brl bigint NOT NULL,
    asaas_payment_id character varying(255),
    campaign_id character varying(255),
    id character varying(255) NOT NULL,
    payment_method character varying(255),
    status character varying(255),
    stripe_session_id character varying(255),
    user_id character varying(255)
);

CREATE TABLE public.referrals (
    converted_at timestamp(6) with time zone,
    created_at timestamp(6) with time zone,
    first_donation_amount_brl bigint NOT NULL,
    first_donation_id character varying(255),
    id character varying(255) NOT NULL,
    referral_code character varying(255),
    referred_user_id character varying(255),
    referrer_id character varying(255),
    source_handle character varying(255),
    status character varying(255)
);

CREATE TABLE public.sponsorship_payments (
    amount_brl bigint NOT NULL,
    paid_at timestamp(6) with time zone,
    author_id character varying(255),
    id character varying(255) NOT NULL,
    sponsor_id character varying(255),
    sponsorship_id character varying(255),
    status character varying(255),
    stripe_invoice_id character varying(255)
);

CREATE TABLE public.sponsorship_tier_perks (
    perk character varying(255),
    tier_id character varying(255) NOT NULL
);

CREATE TABLE public.sponsorship_tiers (
    is_active boolean NOT NULL,
    sort_order integer NOT NULL,
    created_at timestamp(6) with time zone,
    price_brl_monthly bigint NOT NULL,
    description character varying(2000),
    author_id character varying(255),
    id character varying(255) NOT NULL,
    name character varying(255),
    stripe_price_id character varying(255)
);

CREATE TABLE public.sponsorships (
    amount_brl_monthly bigint NOT NULL,
    canceled_at timestamp(6) with time zone,
    current_period_end timestamp(6) with time zone,
    started_at timestamp(6) with time zone,
    total_paid_brl bigint NOT NULL,
    author_id character varying(255),
    campaign_id character varying(255),
    id character varying(255) NOT NULL,
    sponsor_id character varying(255),
    status character varying(255),
    stripe_checkout_session_id character varying(255),
    stripe_customer_id character varying(255),
    stripe_subscription_id character varying(255),
    tier_id character varying(255),
    CONSTRAINT sponsorships_status_check CHECK (((status)::text = ANY ((ARRAY['ACTIVE'::character varying, 'CANCELED'::character varying, 'PAST_DUE'::character varying, 'PAUSED'::character varying, 'INCOMPLETE'::character varying])::text[])))
);

CREATE TABLE public.user_achievements (
    achievement character varying(255),
    user_id character varying(255) NOT NULL
);

CREATE TABLE public.user_roles (
    role character varying(255),
    user_id character varying(255) NOT NULL,
    CONSTRAINT user_roles_role_check CHECK (((role)::text = ANY ((ARRAY['READER'::character varying, 'AUTHOR'::character varying, 'PARTNER'::character varying, 'SPONSOR'::character varying, 'ADMIN'::character varying])::text[])))
);

CREATE TABLE public.user_unlocked_achievements (
    achievement character varying(255),
    user_id character varying(255) NOT NULL
);

CREATE TABLE public.users (
    campaigns_funded integer NOT NULL,
    email_verified boolean DEFAULT false NOT NULL,
    followers_count integer NOT NULL,
    following_count integer NOT NULL,
    points integer NOT NULL,
    privacy_accepted boolean NOT NULL,
    streak_days integer NOT NULL,
    terms_accepted boolean NOT NULL,
    created_at timestamp(6) with time zone,
    kyc_reviewed_at timestamp(6) with time zone,
    kyc_verified_at timestamp(6) with time zone,
    last_activity timestamp(6) with time zone,
    moderated_at timestamp(6) with time zone,
    plan_expires_at timestamp(6) with time zone,
    privacy_accepted_at timestamp(6) with time zone,
    reputation_updated_at timestamp(6) with time zone,
    terms_accepted_at timestamp(6) with time zone,
    total_donated_brl bigint NOT NULL,
    bio character varying(1000),
    account_status character varying(255),
    avatar_url character varying(255),
    birth_date character varying(255),
    cnpj character varying(255),
    company_name character varying(255),
    cover_url character varying(255),
    cpf character varying(255),
    email character varying(255) NOT NULL,
    full_name character varying(255),
    handle character varying(255),
    id character varying(255) NOT NULL,
    kyc_rejection_reason character varying(255),
    kyc_reviewed_by character varying(255),
    kyc_status character varying(255),
    moderated_by character varying(255),
    moderation_action character varying(255),
    moderation_reason character varying(255),
    name character varying(255),
    password_hash character varying(255),
    phone character varying(255),
    plan_type character varying(255),
    referral_code character varying(255),
    reputation_level character varying(255),
    stripe_customer_id character varying(255),
    address jsonb,
    email_preferences jsonb,
    partner_interests jsonb,
    social_links jsonb,
    sponsor_preferences jsonb
);

CREATE TABLE public.work_tags (
    tag character varying(255),
    work_id character varying(255) NOT NULL
);

CREATE TABLE public.works (
    created_at timestamp(6) with time zone,
    moderated_at timestamp(6) with time zone,
    descricao character varying(10000),
    author_id character varying(255),
    categoria character varying(255),
    classificacao_cultural character varying(255),
    cover_url character varying(255),
    id character varying(255) NOT NULL,
    moderated_by character varying(255),
    moderation_action character varying(255),
    moderation_reason character varying(255),
    status character varying(255),
    subcategoria character varying(255),
    tipo_projeto character varying(255),
    titulo character varying(255),
    video_url character varying(255),
    author_preferences jsonb,
    CONSTRAINT works_status_check CHECK (((status)::text = ANY ((ARRAY['DRAFT'::character varying, 'ACTIVE'::character varying, 'COMPLETED'::character varying])::text[])))
);

ALTER TABLE ONLY public.auth_action_tokens
    ADD CONSTRAINT auth_action_tokens_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.campaign_goals
    ADD CONSTRAINT campaign_goals_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.campaign_updates
    ADD CONSTRAINT campaign_updates_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.campaigns
    ADD CONSTRAINT campaigns_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.chat_messages
    ADD CONSTRAINT chat_messages_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.comment_likes
    ADD CONSTRAINT comment_likes_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.comments
    ADD CONSTRAINT comments_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.demo_access_logs
    ADD CONSTRAINT demo_access_logs_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.demos
    ADD CONSTRAINT demos_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.featured_projects
    ADD CONSTRAINT featured_projects_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.follows
    ADD CONSTRAINT follows_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.galleries
    ADD CONSTRAINT galleries_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.gallery_exhibitions
    ADD CONSTRAINT gallery_exhibitions_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.lives
    ADD CONSTRAINT lives_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.notifications
    ADD CONSTRAINT notifications_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.offers
    ADD CONSTRAINT offers_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.pledges
    ADD CONSTRAINT pledges_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.referrals
    ADD CONSTRAINT referrals_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.sponsorship_payments
    ADD CONSTRAINT sponsorship_payments_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.sponsorship_tiers
    ADD CONSTRAINT sponsorship_tiers_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.sponsorships
    ADD CONSTRAINT sponsorships_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_email_key UNIQUE (email);

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.works
    ADD CONSTRAINT works_pkey PRIMARY KEY (id);

CREATE INDEX ix_auth_token_hash ON public.auth_action_tokens USING btree (token_hash);

CREATE INDEX ix_campaigns_work ON public.campaigns USING btree (work_id);

CREATE INDEX ix_chat_from ON public.chat_messages USING btree (from_user_id);

CREATE INDEX ix_chat_to ON public.chat_messages USING btree (to_user_id);

CREATE INDEX ix_comment_likes_comment ON public.comment_likes USING btree (comment_id);

CREATE INDEX ix_comments_work ON public.comments USING btree (work_id);

CREATE INDEX ix_demo_logs_demo ON public.demo_access_logs USING btree (demo_id);

CREATE INDEX ix_demos_work ON public.demos USING btree (work_id);

CREATE INDEX ix_exhibitions_gallery ON public.gallery_exhibitions USING btree (gallery_id);

CREATE INDEX ix_featured_work ON public.featured_projects USING btree (work_id);

CREATE INDEX ix_follows_followed ON public.follows USING btree (followed_id);

CREATE INDEX ix_follows_follower ON public.follows USING btree (follower_id);

CREATE INDEX ix_goals_campaign ON public.campaign_goals USING btree (campaign_id);

CREATE INDEX ix_lives_author ON public.lives USING btree (author_id);

CREATE INDEX ix_notifications_user ON public.notifications USING btree (user_id);

CREATE INDEX ix_offers_work ON public.offers USING btree (work_id);

CREATE INDEX ix_payments_author ON public.sponsorship_payments USING btree (author_id);

CREATE INDEX ix_payments_sponsorship ON public.sponsorship_payments USING btree (sponsorship_id);

CREATE INDEX ix_pledges_campaign ON public.pledges USING btree (campaign_id);

CREATE INDEX ix_pledges_stripe_session ON public.pledges USING btree (stripe_session_id);

CREATE INDEX ix_pledges_user ON public.pledges USING btree (user_id);

CREATE INDEX ix_referrals_referred ON public.referrals USING btree (referred_user_id);

CREATE INDEX ix_referrals_referrer ON public.referrals USING btree (referrer_id);

CREATE INDEX ix_sponsorships_author ON public.sponsorships USING btree (author_id);

CREATE INDEX ix_sponsorships_sponsor ON public.sponsorships USING btree (sponsor_id);

CREATE INDEX ix_sponsorships_stripe_sub ON public.sponsorships USING btree (stripe_subscription_id);

CREATE INDEX ix_tiers_author ON public.sponsorship_tiers USING btree (author_id);

CREATE INDEX ix_updates_campaign ON public.campaign_updates USING btree (campaign_id);

CREATE INDEX ix_updates_work ON public.campaign_updates USING btree (work_id);

CREATE INDEX ix_users_handle ON public.users USING btree (handle);

CREATE INDEX ix_users_referral_code ON public.users USING btree (referral_code);

CREATE INDEX ix_works_author ON public.works USING btree (author_id);

ALTER TABLE ONLY public.gallery_categories
    ADD CONSTRAINT fk2dhbj8wujfhujaoek7d0c2td4 FOREIGN KEY (gallery_id) REFERENCES public.galleries(id);

ALTER TABLE ONLY public.user_unlocked_achievements
    ADD CONSTRAINT fk2jn1g3n9bn6fwd8se9jn3mbtf FOREIGN KEY (user_id) REFERENCES public.users(id);

ALTER TABLE ONLY public.user_achievements
    ADD CONSTRAINT fk6vt5fpu0uta41vny1x6vpk45k FOREIGN KEY (user_id) REFERENCES public.users(id);

ALTER TABLE ONLY public.work_tags
    ADD CONSTRAINT fkdthlb08yuumew4y732891bfn6 FOREIGN KEY (work_id) REFERENCES public.works(id);

ALTER TABLE ONLY public.user_roles
    ADD CONSTRAINT fkhfh9dx7w3ubf1co1vdev94g3f FOREIGN KEY (user_id) REFERENCES public.users(id);

ALTER TABLE ONLY public.live_attendees
    ADD CONSTRAINT fkkk1grl7ux3eh75brrst1umuuh FOREIGN KEY (live_id) REFERENCES public.lives(id);

ALTER TABLE ONLY public.demo_allowed_users
    ADD CONSTRAINT fkovecwmvgm685bvnjwkop53oa4 FOREIGN KEY (demo_id) REFERENCES public.demos(id);

ALTER TABLE ONLY public.sponsorship_tier_perks
    ADD CONSTRAINT fkpsnpb7eplc5ubhmaa9ui83ivy FOREIGN KEY (tier_id) REFERENCES public.sponsorship_tiers(id);
