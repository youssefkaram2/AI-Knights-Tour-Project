from typing import List, Optional, Tuple

from algorithms.genetic import Chromosome, GeneticAlgorithmSolver, TourProblem
from utils.knight_moves import Position


class HillClimber:
    

    def __init__(self, problem: TourProblem, max_iterations: int = 200,
                 sideways_limit: int = 20) -> None:
        self.problem = problem
        self.max_iterations = max_iterations
        self.sideways_limit = sideways_limit
        self.improvements = 0  # statistics: accepted improving moves

    def _legal(self, chromosome: Chromosome, i: int, j: int) -> int:
        
        if j >= len(chromosome):
            return 0
        return 1 if self.problem.is_legal(chromosome[i], chromosome[j]) else 0

    def reversal_delta(self, chromosome: Chromosome, a: int, b: int) -> int:
        
        size = len(chromosome)
        old = self._legal(chromosome, a, a + 1)
        new_first = 1 if self.problem.is_legal(chromosome[a],
                                               chromosome[b]) else 0
        if b + 1 < size:
            old += self._legal(chromosome, b, b + 1)
            new_second = 1 if self.problem.is_legal(chromosome[a + 1],
                                                    chromosome[b + 1]) else 0
        else:
            new_second = 0
        return new_first + new_second - old

    def climb(self, chromosome: Chromosome,
              fitness: int) -> Tuple[Chromosome, int]:

        problem = self.problem
        rng = problem.rng
        current = list(chromosome)
        position_of = [0] * len(current)
        for index, gene in enumerate(current):
            position_of[gene] = index
        sideways_left = self.sideways_limit

        for _ in range(self.max_iterations):
            if fitness == problem.max_fitness:
                break
            broken = [i for i in range(len(current) - 1)
                      if not problem.is_legal(current[i], current[i + 1])]
            rng.shuffle(broken)
            best_move: Optional[Tuple[int, int]] = None
            sideways_move: Optional[Tuple[int, int]] = None

            for i in broken:
            
                for neighbour in problem.adjacency[current[i]]:
                    p = position_of[neighbour]
                    if p > i + 1:
                        a, b = i, p        
                    elif p < i:
                        a, b = p, i        
                    else:
                        continue           
                    delta = self.reversal_delta(current, a, b)
                    if delta > 0:
                        best_move = (a, b)
                        break
                    if delta == 0 and sideways_move is None:
                        sideways_move = (a, b)
                if best_move:
                    break

            if best_move is not None:
                move, gain = best_move, None
                self.improvements += 1
            elif sideways_move is not None and sideways_left > 0:
                move, gain = sideways_move, 0
                sideways_left -= 1
            else:
                break  

            a, b = move
            delta = self.reversal_delta(current, a, b) if gain is None else 0
            current[a + 1:b + 1] = reversed(current[a + 1:b + 1])
            for index in range(a + 1, b + 1):
                position_of[current[index]] = index
            fitness += delta
        return current, fitness


class MemeticAlgorithmSolver(GeneticAlgorithmSolver):


    name = "Memetic Algorithm"

    def __init__(self, n: int, start: Position, population_size: int = 50,
                 mutation_rate: float = 0.2, max_generations: int = 200,
                 local_search_rate: float = 1.0,
                 local_search_iterations: int = 200,
                 sideways_limit: int = 20, **kwargs) -> None:
        super().__init__(n, start, population_size=population_size,
                         mutation_rate=mutation_rate,
                         max_generations=max_generations, **kwargs)
        if not 0.0 <= local_search_rate <= 1.0:
            raise ValueError("local_search_rate must be between 0 and 1.")
        self.local_search_rate = local_search_rate
        self.local_search_iterations = max(1, int(local_search_iterations))
        self.sideways_limit = max(0, int(sideways_limit))
        self.local_search_calls = 0
        self.local_search_gain = 0
        self._climber: Optional[HillClimber] = None

    def improve(self, child: Chromosome,
                fitness: int) -> Tuple[Chromosome, int]:
        
        if self._climber is None or self._climber.problem is not self.problem:
            self._climber = HillClimber(self.problem,
                                        self.local_search_iterations,
                                        self.sideways_limit)
        if self.local_search_rate <= 0.0:
            return child, fitness
        if (self.local_search_rate < 1.0
                and self.rng.random() >= self.local_search_rate):
            return child, fitness
        self.local_search_calls += 1
        improved, new_fitness = self._climber.climb(child, fitness)
        self.local_search_gain += new_fitness - fitness
        return improved, new_fitness

    def _search(self):
        
        self.local_search_calls = 0
        self.local_search_gain = 0
        self._climber = None
        outcome = super()._search()
        outcome.stats["local_search_calls"] = self.local_search_calls
        outcome.stats["local_search_total_gain"] = self.local_search_gain
        return outcome


def local_search_only(problem: TourProblem, chromosome: List[int],
                      iterations: int = 200, sideways_limit: int = 20):
    climber = HillClimber(problem, iterations, sideways_limit)
    return climber.climb(chromosome, problem.fitness(chromosome))
