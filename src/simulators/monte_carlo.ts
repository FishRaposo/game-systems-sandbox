import { Fighter, simulateRound } from "./combat";

export function runBattleSimulation(f1: Fighter, f2: Fighter, simulations: number): { f1Wins: number; f2Wins: number } {
  let f1Wins = 0;
  let f2Wins = 0;
  
  for (let i = 0; i < simulations; i++) {
    const activeF1 = { ...f1 };
    const activeF2 = { ...f2 };
    
    while (activeF1.hp > 0 && activeF2.hp > 0) {
      simulateRound(activeF1, activeF2);
      if (activeF2.hp <= 0) break;
      simulateRound(activeF2, activeF1);
    }
    
    if (activeF1.hp > 0) {
      f1Wins++;
    } else {
      f2Wins++;
    }
  }
  return { f1Wins, f2Wins };
}
