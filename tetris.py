#!/usr/bin/env python3
"""Console-based Tetris clone using curses."""

import curses
import random
import time

# Board dimensions
BOARD_WIDTH = 10
BOARD_HEIGHT = 20

# Timing
INITIAL_FALL_SPEED = 0.5
SPEED_DECREASE_PER_LEVEL = 0.05
MIN_FALL_SPEED = 0.05

# Scoring
SCORE_SINGLE = 100
SCORE_DOUBLE = 300
SCORE_TRIPLE = 500
SCORE_TETRIS = 800
SCORE_SOFT_DROP = 1
SCORE_HARD_DROP = 2

# Lines per level
LINES_PER_LEVEL = 10

# Tetromino definitions - each piece has 4 rotation states
# Coordinates are (row, col) offsets from piece center
TETROMINOES = {
    'I': [
        [(0, -1), (0, 0), (0, 1), (0, 2)],
        [(-1, 1), (0, 1), (1, 1), (2, 1)],
        [(1, -1), (1, 0), (1, 1), (1, 2)],
        [(-1, 0), (0, 0), (1, 0), (2, 0)],
    ],
    'O': [
        [(0, 0), (0, 1), (1, 0), (1, 1)],
        [(0, 0), (0, 1), (1, 0), (1, 1)],
        [(0, 0), (0, 1), (1, 0), (1, 1)],
        [(0, 0), (0, 1), (1, 0), (1, 1)],
    ],
    'T': [
        [(0, -1), (0, 0), (0, 1), (1, 0)],
        [(-1, 0), (0, 0), (1, 0), (0, -1)],
        [(0, -1), (0, 0), (0, 1), (-1, 0)],
        [(-1, 0), (0, 0), (1, 0), (0, 1)],
    ],
    'S': [
        [(0, 0), (0, 1), (1, -1), (1, 0)],
        [(-1, 0), (0, 0), (0, 1), (1, 1)],
        [(0, 0), (0, 1), (1, -1), (1, 0)],
        [(-1, 0), (0, 0), (0, 1), (1, 1)],
    ],
    'Z': [
        [(0, -1), (0, 0), (1, 0), (1, 1)],
        [(0, 0), (1, 0), (-1, 1), (0, 1)],
        [(0, -1), (0, 0), (1, 0), (1, 1)],
        [(0, 0), (1, 0), (-1, 1), (0, 1)],
    ],
    'J': [
        [(0, -1), (0, 0), (0, 1), (1, -1)],
        [(-1, 0), (0, 0), (1, 0), (1, 1)],
        [(0, -1), (0, 0), (0, 1), (-1, 1)],
        [(-1, -1), (-1, 0), (0, 0), (1, 0)],
    ],
    'L': [
        [(0, -1), (0, 0), (0, 1), (1, 1)],
        [(-1, 0), (0, 0), (1, 0), (-1, 1)],
        [(0, -1), (0, 0), (0, 1), (-1, -1)],
        [(-1, 0), (0, 0), (1, 0), (1, -1)],
    ],
}

# Color indices for each piece
PIECE_COLORS = {
    'I': 1,  # Cyan
    'O': 2,  # Yellow
    'T': 3,  # Magenta
    'S': 4,  # Green
    'Z': 5,  # Red
    'J': 6,  # Blue
    'L': 7,  # Orange/White
}

# Wall kick data for standard rotation system (simplified)
WALL_KICKS = [
    (0, 0), (-1, 0), (1, 0), (0, -1), (-1, -1), (1, -1)
]

WALL_KICKS_I = [
    (0, 0), (-2, 0), (2, 0), (-1, 0), (1, 0), (0, -1), (0, -2)
]


class Piece:
    """Represents a tetromino piece."""

    def __init__(self, piece_type):
        self.type = piece_type
        self.rotation = 0
        self.x = BOARD_WIDTH // 2 - 1
        self.y = 0
        self.color = PIECE_COLORS[piece_type]

    def get_blocks(self):
        """Return list of (row, col) positions for all blocks."""
        shape = TETROMINOES[self.type][self.rotation]
        return [(self.y + dy, self.x + dx) for dy, dx in shape]

    def copy(self):
        """Return a copy of this piece."""
        p = Piece(self.type)
        p.rotation = self.rotation
        p.x = self.x
        p.y = self.y
        return p


class GameState:
    """Manages the game state."""

    def __init__(self):
        self.reset()

    def reset(self):
        """Reset the game to initial state."""
        self.board = [[0] * BOARD_WIDTH for _ in range(BOARD_HEIGHT)]
        self.current_piece = None
        self.next_piece = None
        self.score = 0
        self.level = 1
        self.lines_cleared = 0
        self.game_over = False
        self.paused = False
        self.bag = []
        self._fill_bag()
        self.spawn_piece()

    def _fill_bag(self):
        """Fill the piece bag with all 7 pieces shuffled."""
        self.bag = list(TETROMINOES.keys())
        random.shuffle(self.bag)

    def _get_next_piece_type(self):
        """Get the next piece type from the bag."""
        if not self.bag:
            self._fill_bag()
        return self.bag.pop()

    def spawn_piece(self):
        """Spawn a new piece at the top."""
        if self.next_piece is None:
            self.next_piece = Piece(self._get_next_piece_type())

        self.current_piece = self.next_piece
        self.next_piece = Piece(self._get_next_piece_type())

        # Check if spawn position is blocked
        if not self.is_valid_position(self.current_piece):
            self.game_over = True
            return False
        return True

    def is_valid_position(self, piece):
        """Check if a piece is in a valid position."""
        for row, col in piece.get_blocks():
            # Check bounds
            if col < 0 or col >= BOARD_WIDTH:
                return False
            if row >= BOARD_HEIGHT:
                return False
            # Allow pieces above the board
            if row < 0:
                continue
            # Check collision with locked pieces
            if self.board[row][col]:
                return False
        return True

    def lock_piece(self):
        """Lock the current piece into the board."""
        for row, col in self.current_piece.get_blocks():
            if 0 <= row < BOARD_HEIGHT and 0 <= col < BOARD_WIDTH:
                self.board[row][col] = self.current_piece.color

        # Clear completed lines
        lines = self.clear_lines()
        if lines > 0:
            self.lines_cleared += lines
            # Update score based on lines cleared
            if lines == 1:
                self.score += SCORE_SINGLE * self.level
            elif lines == 2:
                self.score += SCORE_DOUBLE * self.level
            elif lines == 3:
                self.score += SCORE_TRIPLE * self.level
            elif lines >= 4:
                self.score += SCORE_TETRIS * self.level

            # Level up
            new_level = self.lines_cleared // LINES_PER_LEVEL + 1
            if new_level > self.level:
                self.level = new_level

    def clear_lines(self):
        """Clear completed lines and return count."""
        lines_to_clear = []
        for row in range(BOARD_HEIGHT):
            if all(self.board[row]):
                lines_to_clear.append(row)

        for row in lines_to_clear:
            del self.board[row]
            self.board.insert(0, [0] * BOARD_WIDTH)

        return len(lines_to_clear)

    def get_fall_speed(self):
        """Calculate current fall speed based on level."""
        speed = INITIAL_FALL_SPEED - (self.level - 1) * SPEED_DECREASE_PER_LEVEL
        return max(speed, MIN_FALL_SPEED)

    def get_ghost_piece(self):
        """Get the ghost piece position (where piece would land)."""
        ghost = self.current_piece.copy()
        while self.is_valid_position(ghost):
            ghost.y += 1
        ghost.y -= 1
        return ghost


def try_move(state, dx, dy):
    """Try to move the current piece."""
    piece = state.current_piece.copy()
    piece.x += dx
    piece.y += dy
    if state.is_valid_position(piece):
        state.current_piece = piece
        return True
    return False


def try_rotate(state, clockwise=True):
    """Try to rotate the current piece with wall kicks."""
    piece = state.current_piece.copy()

    if clockwise:
        piece.rotation = (piece.rotation + 1) % 4
    else:
        piece.rotation = (piece.rotation - 1) % 4

    # Try wall kicks
    kicks = WALL_KICKS_I if piece.type == 'I' else WALL_KICKS
    for kick_x, kick_y in kicks:
        test_piece = piece.copy()
        test_piece.x += kick_x
        test_piece.y += kick_y
        if state.is_valid_position(test_piece):
            state.current_piece = test_piece
            return True

    return False


def soft_drop(state):
    """Move piece down one row."""
    if try_move(state, 0, 1):
        state.score += SCORE_SOFT_DROP
        return True
    return False


def hard_drop(state):
    """Instantly drop piece to the bottom."""
    rows = 0
    while try_move(state, 0, 1):
        rows += 1
    state.score += rows * SCORE_HARD_DROP
    return rows


def init_colors():
    """Initialize curses colors."""
    curses.start_color()
    curses.use_default_colors()

    # Define color pairs
    curses.init_pair(1, curses.COLOR_CYAN, curses.COLOR_CYAN)       # I
    curses.init_pair(2, curses.COLOR_YELLOW, curses.COLOR_YELLOW)   # O
    curses.init_pair(3, curses.COLOR_MAGENTA, curses.COLOR_MAGENTA) # T
    curses.init_pair(4, curses.COLOR_GREEN, curses.COLOR_GREEN)     # S
    curses.init_pair(5, curses.COLOR_RED, curses.COLOR_RED)         # Z
    curses.init_pair(6, curses.COLOR_BLUE, curses.COLOR_BLUE)       # J
    curses.init_pair(7, curses.COLOR_WHITE, curses.COLOR_WHITE)     # L
    curses.init_pair(8, curses.COLOR_WHITE, -1)                     # UI text
    curses.init_pair(9, curses.COLOR_CYAN, -1)                      # Ghost


def draw_block(stdscr, y, x, color_pair, char="[]"):
    """Draw a single block."""
    try:
        stdscr.addstr(y, x, char, curses.color_pair(color_pair))
    except curses.error:
        pass


def draw_border(stdscr, left, top):
    """Draw the game board border."""
    # Top border
    stdscr.addstr(top, left, "+" + "-" * (BOARD_WIDTH * 2) + "+", curses.color_pair(8))

    # Side borders
    for row in range(BOARD_HEIGHT):
        stdscr.addstr(top + 1 + row, left, "|", curses.color_pair(8))
        stdscr.addstr(top + 1 + row, left + BOARD_WIDTH * 2 + 1, "|", curses.color_pair(8))

    # Bottom border
    stdscr.addstr(top + BOARD_HEIGHT + 1, left, "+" + "-" * (BOARD_WIDTH * 2) + "+", curses.color_pair(8))


def draw_board(stdscr, state, left, top):
    """Draw the game board with locked pieces."""
    for row in range(BOARD_HEIGHT):
        for col in range(BOARD_WIDTH):
            cell = state.board[row][col]
            if cell:
                draw_block(stdscr, top + 1 + row, left + 1 + col * 2, cell)


def draw_piece(stdscr, piece, left, top, ghost=False):
    """Draw a piece on the board."""
    for row, col in piece.get_blocks():
        if row >= 0:
            if ghost:
                try:
                    stdscr.addstr(top + 1 + row, left + 1 + col * 2, "[]",
                                curses.color_pair(9) | curses.A_DIM)
                except curses.error:
                    pass
            else:
                draw_block(stdscr, top + 1 + row, left + 1 + col * 2, piece.color)


def draw_preview(stdscr, piece, left, top):
    """Draw the next piece preview."""
    stdscr.addstr(top, left, "Next:", curses.color_pair(8))

    # Draw preview box
    for dy in range(4):
        for dx in range(4):
            stdscr.addstr(top + 1 + dy, left + dx * 2, "  ")

    # Draw piece centered in preview
    shape = TETROMINOES[piece.type][0]
    for dy, dx in shape:
        draw_block(stdscr, top + 2 + dy, left + 2 + dx * 2, piece.color)


def draw_ui(stdscr, state, left, top):
    """Draw the UI panel (score, level, etc)."""
    stdscr.addstr(top, left, f"Score: {state.score}", curses.color_pair(8))
    stdscr.addstr(top + 1, left, f"Level: {state.level}", curses.color_pair(8))
    stdscr.addstr(top + 2, left, f"Lines: {state.lines_cleared}", curses.color_pair(8))

    # Next piece preview
    draw_preview(stdscr, state.next_piece, left, top + 4)

    # Controls
    stdscr.addstr(top + 10, left, "Controls:", curses.color_pair(8))
    stdscr.addstr(top + 11, left, "Arrow keys: Move", curses.color_pair(8))
    stdscr.addstr(top + 12, left, "Up: Rotate", curses.color_pair(8))
    stdscr.addstr(top + 13, left, "Space: Drop", curses.color_pair(8))
    stdscr.addstr(top + 14, left, "P: Pause", curses.color_pair(8))
    stdscr.addstr(top + 15, left, "Q: Quit", curses.color_pair(8))


def render(stdscr, state, board_left, board_top):
    """Render the entire game."""
    stdscr.clear()

    # Draw border
    draw_border(stdscr, board_left, board_top)

    # Draw locked pieces
    draw_board(stdscr, state, board_left, board_top)

    # Draw ghost piece
    if state.current_piece and not state.paused:
        ghost = state.get_ghost_piece()
        draw_piece(stdscr, ghost, board_left, board_top, ghost=True)

    # Draw current piece
    if state.current_piece and not state.paused:
        draw_piece(stdscr, state.current_piece, board_left, board_top)

    # Draw UI
    ui_left = board_left + BOARD_WIDTH * 2 + 4
    draw_ui(stdscr, state, ui_left, board_top)

    # Pause overlay
    if state.paused:
        msg = "PAUSED - Press P to continue"
        stdscr.addstr(board_top + BOARD_HEIGHT // 2,
                     board_left + (BOARD_WIDTH * 2 - len(msg)) // 2 + 1,
                     msg, curses.color_pair(8) | curses.A_BOLD)

    stdscr.refresh()


def show_game_over(stdscr, state, board_left, board_top):
    """Show game over screen."""
    stdscr.clear()

    height, width = stdscr.getmaxyx()
    center_y = height // 2
    center_x = width // 2

    messages = [
        "GAME OVER",
        "",
        f"Final Score: {state.score}",
        f"Level: {state.level}",
        f"Lines: {state.lines_cleared}",
        "",
        "Press R to restart",
        "Press Q to quit",
    ]

    for i, msg in enumerate(messages):
        y = center_y - len(messages) // 2 + i
        x = center_x - len(msg) // 2
        if y >= 0 and y < height and x >= 0:
            try:
                if i == 0:
                    stdscr.addstr(y, x, msg, curses.color_pair(5) | curses.A_BOLD)
                else:
                    stdscr.addstr(y, x, msg, curses.color_pair(8))
            except curses.error:
                pass

    stdscr.refresh()


def handle_input(state, key):
    """Handle keyboard input."""
    if key == -1:
        return None

    if state.game_over:
        if key == ord('r') or key == ord('R'):
            return 'restart'
        elif key == ord('q') or key == ord('Q'):
            return 'quit'
        return None

    if key == ord('p') or key == ord('P'):
        state.paused = not state.paused
        return None

    if state.paused:
        return None

    if key == curses.KEY_LEFT:
        try_move(state, -1, 0)
    elif key == curses.KEY_RIGHT:
        try_move(state, 1, 0)
    elif key == curses.KEY_DOWN:
        soft_drop(state)
    elif key == curses.KEY_UP:
        try_rotate(state, clockwise=True)
    elif key == ord(' '):
        hard_drop(state)
        return 'lock'
    elif key == ord('z') or key == ord('Z'):
        try_rotate(state, clockwise=False)
    elif key == ord('q') or key == ord('Q'):
        return 'quit'

    return None


def game_loop(stdscr):
    """Main game loop."""
    # Initialize curses
    curses.curs_set(0)
    stdscr.nodelay(True)
    stdscr.timeout(50)
    init_colors()

    # Calculate board position
    height, width = stdscr.getmaxyx()
    board_left = max(2, (width - BOARD_WIDTH * 2 - 20) // 2)
    board_top = max(1, (height - BOARD_HEIGHT - 2) // 2)

    # Initialize game
    state = GameState()

    last_fall = time.time()

    while True:
        current_time = time.time()

        # Handle input
        key = stdscr.getch()
        action = handle_input(state, key)

        if action == 'quit':
            break
        elif action == 'restart':
            state.reset()
            last_fall = time.time()
            continue
        elif action == 'lock':
            state.lock_piece()
            if not state.spawn_piece():
                state.game_over = True
            last_fall = current_time

        if state.game_over:
            show_game_over(stdscr, state, board_left, board_top)
            continue

        if state.paused:
            render(stdscr, state, board_left, board_top)
            continue

        # Automatic piece falling
        if current_time - last_fall >= state.get_fall_speed():
            if not try_move(state, 0, 1):
                state.lock_piece()
                if not state.spawn_piece():
                    state.game_over = True
            last_fall = current_time

        # Render
        render(stdscr, state, board_left, board_top)


def main():
    """Entry point."""
    try:
        curses.wrapper(game_loop)
    except KeyboardInterrupt:
        pass
    print("Thanks for playing Tetris!")


if __name__ == "__main__":
    main()
