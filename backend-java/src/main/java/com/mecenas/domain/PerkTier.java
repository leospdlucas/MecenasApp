package com.mecenas.domain;

import java.util.ArrayList;
import java.util.List;

/** Tier de recompensa de uma campanha (embutido em Campaign.perks). */
public class PerkTier {
    public String tierName;
    public long minAmountBrl;
    public List<String> rewards = new ArrayList<>();
    public Integer limit;
}
