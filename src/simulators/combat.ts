export interface Fighter {
  name: string;
  hp: number;
  attack: number;
  critRate: number;
  dodgeRate: number;
}

export function simulateRound(attacker: Fighter, defender: Fighter): string {
  if (Math.random() < defender.dodgeRate) {
    return `${defender.name} dodged the attack from ${attacker.name}!`;
  }
  
  let isCrit = Math.random() < attacker.critRate;
  let damage = isCrit ? attacker.attack * 2 : attacker.attack;
  defender.hp = Math.max(0, defender.hp - damage);
  
  return `${attacker.name} hit ${defender.name} for ${damage} damage (Crit: ${isCrit}). ${defender.name} HP left: ${defender.hp}`;
}
