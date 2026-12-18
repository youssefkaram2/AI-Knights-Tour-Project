import itertools
import random
import time
from typing import List, Optional, Sequence, Tuple

from algorithms.base import KnightTourSolver, SearchOutcome
from utils.knight_moves import (Position, build_adjacency, index_to_position,
                                position_to_index)
from utils.validation import validate_ga_parameters

Chromosome = List[int]


class TourProblem:


    def __init__(self, n: int, start: Position,
                 rng: random.Random) -> None:
        self.n = n
        self.size = n * n
        self.start_index = position_to_index(start, n)
        self.rng = rng
        self.adjacency = build_adjacency(n)
        
        self.adjacent_sets = [set(neighbours) for neighbours in self.adjacency]
        self.max_fitness = self.size - 1

    
    def is_legal(self, a: int, b: int) -> bool:
        
        return b in self.adjacent_sets[a]

    def fitness(self, chromosome: Sequence[int]) -> int:
        
        adjacent = self.adjacent_sets
        return sum(1 for i in range(len(chromosome) - 1)
                   if chromosome[i + 1] in adjacent[chromosome[i]])

    def legal_prefix_length(self, chromosome: Sequence[int]) -> int:
        
        length = 1
        for i in range(len(chromosome) - 1):
            if not self.is_legal(chromosome[i], chromosome[i + 1]):
                break
            length += 1
        return length

    def to_positions(self, chromosome: Sequence[int]) -> List[Position]:
        
        return [index_to_position(index, self.n) for index in chromosome]

    def is_permutation(self, chromosome: Sequence[int]) -> bool:
    
        return (len(chromosome) == self.size
                and set(chromosome) == set(range(self.size))
                and chromosome[0] == self.start_index)

   
    def random_chromosome(self) -> Chromosome:
        
        rest = [i for i in range(self.size) if i != self.start_index]
        self.rng.shuffle(rest)
        return [self.start_index] + rest

    def knight_walk_chromosome(self) -> Chromosome:

        chromosome = [self.start_index]
        visited = {self.start_index}
        current = self.start_index
        while True:
            options = [s for s in self.adjacency[current] if s not in visited]
            if not options:
                break
            current = self.rng.choice(options)
            chromosome.append(current)
            visited.add(current)
        rest = [i for i in range(self.size) if i not in visited]
        self.rng.shuffle(rest)
        return chromosome + rest

    
    def order_crossover(self, parent_a: Chromosome,
                        parent_b: Chromosome) -> Chromosome:

        size = self.size
        if size <= 2:
            return list(parent_a)
        cut1, cut2 = sorted(self.rng.sample(range(1, size), 2))
        child: List[Optional[int]] = [None] * size
        child[0] = parent_a[0]
        child[cut1:cut2 + 1] = parent_a[cut1:cut2 + 1]
        taken = set(child[cut1:cut2 + 1])
        taken.add(child[0])

        order = parent_b[cut2 + 1:] + parent_b[1:cut2 + 1]
        fill_genes = (g for g in order if g not in taken)
        fill_positions = list(range(cut2 + 1, size)) + list(range(1, cut1))
        for position in fill_positions:
            child[position] = next(fill_genes)
        return child  

    def pmx_crossover(self, parent_a: Chromosome,
                      parent_b: Chromosome) -> Chromosome:

        size = self.size
        if size <= 2:
            return list(parent_a)
        cut1, cut2 = sorted(self.rng.sample(range(1, size), 2))
        child: List[Optional[int]] = [None] * size
        child[0] = parent_a[0]
        child[cut1:cut2 + 1] = parent_a[cut1:cut2 + 1]
        in_slice = set(parent_a[cut1:cut2 + 1])
        position_in_b = {gene: i for i, gene in enumerate(parent_b)}
        for i in range(cut1, cut2 + 1):
            gene = parent_b[i]
            if gene in in_slice:
                continue
            target = i
            while cut1 <= target <= cut2:
                target = position_in_b[parent_a[target]]
            child[target] = gene
        for i in range(size):
            if child[i] is None:
                child[i] = parent_b[i]
        return child  

    def crossover(self, parent_a: Chromosome, parent_b: Chromosome,
                  kind: str = "ox") -> Chromosome:
        
        if kind == "pmx":
            return self.pmx_crossover(parent_a, parent_b)
        return self.order_crossover(parent_a, parent_b)

    def swap_mutation(self, chromosome: Chromosome) -> None:
        
        if self.size <= 2:
            return
        i, j = self.rng.sample(range(1, self.size), 2)
        chromosome[i], chromosome[j] = chromosome[j], chromosome[i]

    def inversion_mutation(self, chromosome: Chromosome) -> None:
        
        if self.size <= 2:
            return
        i, j = sorted(self.rng.sample(range(1, self.size), 2))
        chromosome[i:j + 1] = reversed(chromosome[i:j + 1])

    def mutate(self, chromosome: Chromosome, kind: str = "mixed") -> None:

        if kind == "mixed":
            kind = "swap" if self.rng.random() < 0.5 else "inversion"
        if kind == "swap":
            self.swap_mutation(chromosome)
        else:
            self.inversion_mutation(chromosome)


class GeneticAlgorithmSolver(KnightTourSolver):


    name = "Genetic Algorithm"
    uses_generations = True


    SELECTIONS = ("tournament", "roulette", "rank")
    CROSSOVERS = ("ox", "pmx")
    MUTATIONS = ("swap", "inversion", "mixed")
    SURVIVORS = ("generational", "mu_plus_lambda")

    def __init__(self, n: int, start: Position, population_size: int = 100,
                 mutation_rate: float = 0.2, max_generations: int = 500,
                 crossover_rate: float = 0.9, elite_size: int = 2,
                 tournament_size: int = 3, init_strategy: str = "knight_walk",
                 time_limit: float = 60.0, seed: Optional[int] = None,
                 selection: str = "tournament", crossover: str = "ox",
                 mutation: str = "mixed", survivor: str = "generational",
                 progress_callback=None, stop_event=None) -> None:
        super().__init__(n, start, progress_callback, stop_event)
        for value, allowed, label in (
                (selection, self.SELECTIONS, "selection"),
                (crossover, self.CROSSOVERS, "crossover"),
                (mutation, self.MUTATIONS, "mutation"),
                (survivor, self.SURVIVORS, "survivor")):
            if value not in allowed:
                raise ValueError(f"{label} must be one of {allowed} "
                                 f"(got '{value}').")
        self.selection = selection
        self.crossover = crossover
        self.mutation = mutation
        self.survivor = survivor
        params = validate_ga_parameters(population_size, mutation_rate,
                                        max_generations, crossover_rate,
                                        elite_size)
        self.population_size = params["population_size"]
        self.mutation_rate = params["mutation_rate"]
        self.max_generations = params["max_generations"]
        self.crossover_rate = params["crossover_rate"]
        self.elite_size = params["elite_size"]
        self.tournament_size = max(2, int(tournament_size))
        if init_strategy not in ("knight_walk", "random"):
            raise ValueError("init_strategy must be 'knight_walk' or "
                             "'random'.")
        self.init_strategy = init_strategy
        self.time_limit = time_limit
        self.rng = random.Random(seed)
        self.problem: Optional[TourProblem] = None
        self.history: List[int] = []          
        self.gen_best_history: List[int] = []  
        self.avg_history: List[float] = []     
        self._cum_weights: Optional[List[float]] = None


    def initialize_population(self) -> List[Chromosome]:
        
        make = (self.problem.knight_walk_chromosome
                if self.init_strategy == "knight_walk"
                else self.problem.random_chromosome)
        return [make() for _ in range(self.population_size)]

    def tournament_selection(self, population: List[Chromosome],
                             fitnesses: List[int]) -> Chromosome:
        
        contenders = self.rng.sample(range(len(population)),
                                     min(self.tournament_size,
                                         len(population)))
        winner = max(contenders, key=lambda i: fitnesses[i])
        return population[winner]

    def prepare_selection(self, fitnesses: List[int]) -> None:
  
        if self.selection == "roulette":
            
            weights = [f + 1 for f in fitnesses]
        elif self.selection == "rank":
            order = sorted(range(len(fitnesses)), key=lambda i: fitnesses[i])
            weights = [0] * len(fitnesses)
            for rank, index in enumerate(order, start=1):
                weights[index] = rank        
        else:
            self._cum_weights = None
            return
        self._cum_weights = list(itertools.accumulate(weights))

    def select_parent(self, population: List[Chromosome],
                      fitnesses: List[int]) -> Chromosome:
        
        if self.selection == "tournament":
            return self.tournament_selection(population, fitnesses)
        if self._cum_weights is None:
            self.prepare_selection(fitnesses)
        index = self.rng.choices(range(len(population)),
                                 cum_weights=self._cum_weights, k=1)[0]
        return population[index]

    def create_child(self, population: List[Chromosome],
                     fitnesses: List[int]) -> Chromosome:
        
        parent_a = self.select_parent(population, fitnesses)
        parent_b = self.select_parent(population, fitnesses)
        if self.rng.random() < self.crossover_rate:
            child = self.problem.crossover(parent_a, parent_b,
                                           self.crossover)
        else:
            child = list(parent_a)
        if self.rng.random() < self.mutation_rate:
            self.problem.mutate(child, self.mutation)
        return child

    def next_generation(self, population: List[Chromosome],
                        fitnesses: List[int]):

        problem = self.problem
        self.prepare_selection(fitnesses)
        ranked = sorted(range(len(population)),
                        key=lambda i: fitnesses[i], reverse=True)

        if self.survivor == "mu_plus_lambda":
            children, child_fits = [], []
            while len(children) < self.population_size:
                child = self.create_child(population, fitnesses)
                child_fitness = problem.fitness(child)
                child, child_fitness = self.improve(child, child_fitness)
                children.append(child)
                child_fits.append(child_fitness)
                if child_fitness == problem.max_fitness:
                    break
            pool = population + children
            pool_fits = fitnesses + child_fits
            order = sorted(range(len(pool)), key=lambda i: pool_fits[i],
                           reverse=True)[:self.population_size]
            return ([pool[i] for i in order], [pool_fits[i] for i in order])

        next_population = [list(population[i])
                           for i in ranked[:self.elite_size]]
        next_fitnesses = [fitnesses[i] for i in ranked[:self.elite_size]]
        while len(next_population) < self.population_size:
            child = self.create_child(population, fitnesses)
            child_fitness = problem.fitness(child)
            child, child_fitness = self.improve(child, child_fitness)
            next_population.append(child)
            next_fitnesses.append(child_fitness)
            if child_fitness == problem.max_fitness:
                break  
        return next_population, next_fitnesses

    def improve(self, child: Chromosome, fitness: int) -> Tuple[Chromosome,
                                                                 int]:
  
        return child, fitness

    
    def _search(self) -> SearchOutcome:
        
        self.problem = TourProblem(self.n, self.start, self.rng)
        problem = self.problem
        deadline = time.perf_counter() + self.time_limit

        population = self.initialize_population()
        population, fitnesses = self._evaluate_initial(population)

        best_index = max(range(len(population)), key=lambda i: fitnesses[i])
        best = list(population[best_index])
        best_fitness = fitnesses[best_index]
        self.history = [best_fitness]
        self.gen_best_history = [best_fitness]
        self.avg_history = [sum(fitnesses) / len(fitnesses)]
        generation = 0
        stop_reason = "maximum generations reached"

        while best_fitness < problem.max_fitness:
            if generation >= self.max_generations:
                break
            if self.is_cancelled():
                stop_reason = "cancelled by user"
                break
            if time.perf_counter() > deadline:
                stop_reason = f"time limit of {self.time_limit:g} s reached"
                break
            generation += 1

            population, fitnesses = self.next_generation(population,
                                                         fitnesses)
            gen_best = max(range(len(population)), key=lambda i: fitnesses[i])
            if fitnesses[gen_best] > best_fitness:
                best = list(population[gen_best])
                best_fitness = fitnesses[gen_best]
            self.history.append(best_fitness)
            self.gen_best_history.append(fitnesses[gen_best])
            self.avg_history.append(sum(fitnesses) / len(fitnesses))
            self._report_progress(generation=generation,
                                  best_fitness=best_fitness,
                                  max_fitness=problem.max_fitness,
                                  average_fitness=sum(fitnesses) /
                                  len(fitnesses))

        assert problem.is_permutation(best), "operators broke the permutation"
        positions = problem.to_positions(best)
        prefix = problem.legal_prefix_length(best)
        stats = {"history": self.history,
                 "gen_best_history": self.gen_best_history,
                 "avg_history": self.avg_history,
                 "selection": self.selection,
                 "crossover": self.crossover,
                 "mutation": self.mutation,
                 "survivor": self.survivor,
                 "elite_size": self.elite_size,
                 "population_size": self.population_size,
                 "mutation_rate": self.mutation_rate,
                 "best_chromosome": positions,
                 "legal_prefix": prefix}

        if best_fitness == problem.max_fitness:
            return SearchOutcome(
                solution=positions, best_path=positions,
                fitness=best_fitness, max_fitness=problem.max_fitness,
                generations=generation, stats=stats,
                message=(f"{self.name} found a complete tour in generation "
                         f"{generation}."))
        return SearchOutcome(
            solution=None, best_path=positions[:prefix],
            fitness=best_fitness, max_fitness=problem.max_fitness,
            generations=generation, stats=stats,
            message=(f"No complete tour: {stop_reason}. Best chromosome has "
                     f"{best_fitness}/{problem.max_fitness} legal moves; its "
                     f"legal prefix covers {prefix} squares."))

    def _evaluate_initial(self, population: List[Chromosome]):

        return population, [self.problem.fitness(c) for c in population]
