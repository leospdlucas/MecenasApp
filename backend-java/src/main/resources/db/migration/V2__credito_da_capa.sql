-- V2 — crédito da foto de capa (licenças CC BY / CC BY-SA exigem atribuição).
ALTER TABLE public.works ADD COLUMN cover_credit character varying(500);
ALTER TABLE public.works ADD COLUMN cover_credit_url character varying(1000);
