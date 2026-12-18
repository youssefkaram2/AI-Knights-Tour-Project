from typing import Callable, List, Optional, Sequence, Tuple

Position = Tuple[int, int]


class PathAnimator:


    MIN_DELAY_MS = 5
    MAX_DELAY_MS = 2000

    def __init__(self, board,
                 on_step: Optional[Callable[[int, int], None]] = None,
                 on_finish: Optional[Callable[[], None]] = None) -> None:
        self.board = board
        self.on_step = on_step
        self.on_finish = on_finish
        self.path: List[Position] = []
        self.current_step = 0
        self.delay_ms = 200
        self.is_playing = False
        self._after_id = None

   
    def load(self, path: Sequence[Position]) -> None:
        
        self.stop()
        self.path = list(path)
        self.current_step = 1 if self.path else 0
        self.board.set_path(self.path, self.current_step)
        self._notify()

    def set_speed(self, delay_ms: float) -> None:
        
        self.delay_ms = int(max(self.MIN_DELAY_MS,
                                min(self.MAX_DELAY_MS, delay_ms)))

    
    def play(self) -> None:
        
        if not self.path:
            return
        if self.current_step >= len(self.path):
            self.current_step = 1  
            self.board.show_steps(self.current_step)
        self.is_playing = True
        self._schedule()

    def pause(self) -> None:
        
        self.is_playing = False
        self._cancel()

    def toggle(self) -> None:
        if self.is_playing:
            self.pause()
        else:
            self.play()

    def stop(self) -> None:
        self.pause()

    def step_forward(self) -> None:
       
        self.pause()
        self._advance()

    def step_backward(self) -> None:
      
        self.pause()
        if self.current_step > 1:
            self.current_step -= 1
            self.board.show_steps(self.current_step)
            self._notify()

    def show_all(self) -> None:
       
        self.pause()
        self.current_step = len(self.path)
        self.board.show_steps(self.current_step)
        self._notify()

    def reset(self) -> None:
       
        self.stop()
        self.path = []
        self.current_step = 0
        self._notify()


    def _advance(self) -> bool:
        
        if self.current_step >= len(self.path):
            return False
        self.current_step += 1
        self.board.show_steps(self.current_step)
        self._notify()
        if self.current_step >= len(self.path) and self.on_finish:
            self.on_finish()
        return True

    def _tick(self) -> None:
       
        self._after_id = None
        if not self.is_playing:
            return
        if self._advance() and self.current_step < len(self.path):
            self._schedule()
        else:
            self.is_playing = False

    def _schedule(self) -> None:
        self._cancel()
        self._after_id = self.board.after(self.delay_ms, self._tick)

    def _cancel(self) -> None:
        if self._after_id is not None:
            try:
                self.board.after_cancel(self._after_id)
            except Exception: 
                pass
            self._after_id = None

    def _notify(self) -> None:
        if self.on_step:
            self.on_step(self.current_step, len(self.path))
