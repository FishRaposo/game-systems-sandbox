import { createRng, Rng } from "./rng";

export interface Fighter {
  name: string;
  hp: number;
  attack: number;
  /** Flat damage reduction applied per hit (floored at 1 when attack > 0). */
  defense?: number;
  critRate: number;
  dodgeRate: number;
}

export interface RoundResult {
  log: string;
  attacker: string;
  defender: string;
  dodged: boolean;
  crit: boolean;
  damage: number;
  defenderHp: number;
}

/**
 * Resolve a single combat round. `attacker` strikes `defender`, mutating
 * `defender.hp` in place (so the Monte-Carlo loop can run many rounds cheaply).
 *
 * Order of resolution: dodge check -> crit roll -> damage = (attack - defense),
 * doubled on crit, floored at 1 whenever the attacker has any attack at all.
 *
 * An optional `rng` makes the round deterministic; when omitted a fresh
 * time-seeded generator is used so casual one-off calls still feel random.
 */
export function simulateRound(
  attacker: Fighter,
  defender: Fighter,
  rng: Rng = createRng(),
): RoundResult {
  const base = {
    attacker: attacker.name,
    defender: defender.name,
  };

  if (rng.next() < defender.dodgeRate) {
    return {
      ...base,
      log: `${defender.name} dodged the attack from ${attacker.name}!`,
      dodged: true,
      crit: false,
      damage: 0,
      defenderHp: defender.hp,
    };
  }

  const isCrit = rng.next() < attacker.critRate;
  const defense = defender.defense ?? 0;
  let damage = attacker.attack - defense;
  // Any attack always lands for at least 1; a zero-attack fighter deals nothing.
  if (attacker.attack > 0) {
    damage = Math.max(1, damage);
  } else {
    damage = 0;
  }
  if (isCrit) {
    damage *= 2;
  }

  defender.hp = Math.max(0, defender.hp - damage);

  return {
    ...base,
    log: `${attacker.name} hit ${defender.name} for ${damage} damage (Crit: ${isCrit}). ${defender.name} HP left: ${defender.hp}`,
    dodged: false,
    crit: isCrit,
    damage,
    defenderHp: defender.hp,
  };
}
