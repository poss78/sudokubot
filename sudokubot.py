import pyautogui as pag
from colorama import Fore
import ctypes, os, time

# 고정값
def init():
    return (
            (364, 221), # Start_Pos = SP
            496, # Board_Size = BS
            [0, 56, 55, 55, 55, 55, 56, 54, 55] # Square_Size = SS
            )

# 클릭 제어 함수
def click(x, y):
    ctypes.windll.user32.SetCursorPos(x, y)
    ctypes.windll.user32.mouse_event(2, 0, 0, 0, 0)
    ctypes.windll.user32.mouse_event(4, 0, 0, 0, 0)

# 키(1, 2, 3, 4, 5, 6, 7, 8, 9) 제어 함수
def send_key(keys):
    VK_dict = {1 : 0x31, 2 : 0x32, 3 : 0x33, 4 : 0x34, 5 : 0x35, 6 : 0x36, 7 : 0x37, 8 : 0x38, 9 : 0x39}
    for key in keys:
        ctypes.windll.user32.keybd_event(VK_dict[key], 0, 0, 0)
        ctypes.windll.user32.keybd_event(VK_dict[key], 0, 2, 0)

# 2차원 리스트 상 좌표를 모니터 좌표로 변경 해주는 함수
def pos_converter(pos):
    MOVE = [0, 56, 55, 55, 55, 55, 56, 54, 55]
    mx, my = 364 + sum(MOVE[ : pos[1] + 1]), 221 + sum(MOVE[ : pos[0] + 1])
    return (mx, my)

# 깔끔한 보드 출력을 위한 함수
def print_board():
    for idx1, low in enumerate(board, 1):
        for idx2, num in enumerate(low, 1):
            print(num, end=" ")
            if idx2 % 3 == 0 and idx2 != 9:
                print("|", end=" ")
        if idx1 % 3 == 0 and idx1 != 9:
            print("\n" + "-" * 21)
        else:
            print()

# 모니터 보드를 2차원 리스트로 변환 해주는 함수
def create_board():
    board = [[0 for _ in range(9)] for _ in range(9)]

    for i in range(1, 10):
        try:
            # 이미지를 기반으로 찾은 좌표들 (중복된 위치가 포함됨)
            raw_num = pag.locateAllOnScreen(f"number/{i}.png", grayscale=True, confidence=0.85, region=(SP[0], SP[1], BS, BS))
            raw_num_pos = [(int(box.left), int(box.top)) for box in raw_num]
            
            # 중복된 위치를 가지는 요소 중 초기값만 가져오는 작업
            num_pos = []
            for r_pos in raw_num_pos:
                over_pos = True
                for n_pos in num_pos:
                    # 만일 요소끼리의 값이 10 미만으로 차이가 난다면 중복된 위치로 판단
                    distance = ((n_pos[0] - r_pos[0]) ** 2 + (n_pos[1] - r_pos[1]) ** 2) ** 0.5
                    if distance < 10:
                        over_pos = False
                        break
                if over_pos:
                    num_pos.append(r_pos)

            # 중복을 제거한 좌표 리스트를 리스트로 변환하는 작업
            for point in num_pos:
                grid_x = (point[0] - SP[0]) // 55
                grid_y = (point[1] - SP[1]) // 55
                
                # 계산한 grid_x, grid_y값이 리스트 내에서 가질 수 있는 값인 0 ~ 8 사이가 아니라면,
                # 계산된 위치에 값이 없다면 (이는 같은 숫자를 다른 숫자로 인식해버리는 문제를 해결)
                if 0 <= grid_x < 9 and 0 <= grid_y < 9:
                    if not board[grid_y][grid_x]:
                        board[grid_y][grid_x] = i
        # pag.locateAllOnScreen()함수는 값을 찾지 못하면 에러가 발생
        # 근데 보드에 해당 숫자가 없을 수도 있기에 try-except문으로 제어.
        except:
            pass
    
    # 초기 생성 보드는 모두 0으로 채워져 있는데 중복을 제거한 보드의 값이 {0}이면 아무런 값도 못찾은 거임.
    # 고로 실행 중지.
    if set(sum(board, [])) == {0}:
        print(f"[{Fore.RED}#{Fore.RESET}]not found")
        exit()
    return board

# 빈 칸에 대한 후보 숫자 구하기
def Memo_Search():
    cases = {}
    for y in range(9):
        for x in range(9):
            if board[y][x] == 0:
                num_y = [board[ey][x] for ey in range(9) if board[ey][x]]
                num_x = [board[y][ex] for ex in range(9) if board[y][ex]]
                by, bx = (y // 3) * 3, (x // 3) * 3
                num_box = sum([[board[ey][ex] for ex in range(bx, bx + 3) if board[ey][ex]] for ey in range(by, by + 3)], [])

                case = sorted(list({1, 2, 3, 4, 5, 6, 7, 8, 9} - set(num_y + num_x + num_box)))
                cases[(y, x)] = case
    return cases

# 특정 칸에 영향을 받는 혹은 영향을 주는 가로, 세로, 박스의 후보 숫자 구하기
def ltb_Search(pos):
    y, x = pos
    num_y = {(ey, x) : cases[(ey, x)] for ey in range(9) if ey != y and (ey, x) in cases}
    num_x = {(y, ex) : cases[(y, ex)] for ex in range(9) if ex != x and (y, ex) in cases}
    by, bx = (y // 3) * 3, (x // 3) * 3 # box range
    box = {(ey, ex) : cases[(ey, ex)] for ex in range(bx, bx + 3) for ey in range(by, by + 3) if (ey, ex) != pos and (ey, ex) in cases}
    return (num_x, num_y, box)

# 답을 구한 칸에 영향을 받는 가로, 세로, 박스의 후보 수 및 본인 후보 지우기
def Update(pos, num, ltb):
    y, x = pos
    board[y][x] = num
    del cases[pos]
    solved_pos.append(pos)
    for ey, ex in ltb.keys():
        if board[ey][ex] == 0 and num in cases[(ey, ex)]:
            cases[(ey, ex)].remove(num)

def Apply_memo(cases):
    click(1100, 300)
    for pos, nums in cases.items():
        mx, my = pos_converter(pos)
        click(mx + 3, my + 3)
        send_key(nums)

    click(1100, 300)

def Apply(solved_pos):
    for pos in solved_pos:
        mx, my = pos_converter(pos)
        click(mx + 3, my + 3)
        send_key([board[pos[0]][pos[1]]])

def Delete_memo(pos_list, nums):
    cvt = False
    for pos in pos_list:
        del2point = sorted(list(set(cases[pos]) - set(nums)))
        if cases[pos] != del2point:
            cases[pos] = del2point
            cvt = True
    return cvt

# 해결 함수
def Solver(pos, memo, ltb, log):
    left, top, box = ltb

    # full unit, naked single
    if len(memo) == 1:
        if log: 
            print(f"full unit, naked single : {pos} = {memo[0]}")
        Update(pos, memo[0], left | top | box)
        return True

    # intersetion(pointing, Claiming)
    bl, lb = (set(box) - set(left)), (set(left) - set(box))
    bt, tb = (set(box) - set(top)), (set(top) - set(box))
    for num in memo:
        for key, name in zip([(bl, lb), (bt, tb), (lb, bl), (tb, bt)], ["left-box", "top-box", "box-left", "box-top"]):
            if num not in sum([cases[p] for p in key[0]], []):
                cvt = Delete_memo(key[1], {num})
                if cvt:
                    if log: 
                        print(f"intersetion(pointing, Claiming) : {pos} = {name} => del {num}")
                    return True
    
    for l_t_b, idx in zip(ltb, ["left", "top", "box"]):
        # hidden single
        del2num = list(set(memo) - set(sum(l_t_b.values(), [])))
        if len(del2num) == 1:
            if log: print(f"hidden single : {pos} = {idx} / {del2num[0]}")
            Update(pos, del2num[0], left | top | box)
            return True

        # naked subsets
        ltb_pos = list(l_t_b.keys())
        for n in range(len(l_t_b) - 1, 1, -1):
            idx_list = {i : i - 1 for i in range(1, n)}
            loop = True
            while loop:
                loop = False
                pair = set(memo)
                pos_list = [pos]
                for i in range(1, n):
                    pair = pair | set(l_t_b[ltb_pos[idx_list[i]]])
                    pos_list.append(ltb_pos[idx_list[i]])
                if n == len(pair):
                    pos_list = sorted(pos_list, key=lambda p: (p[0], p[1]))
                    if pos_list not in pair_list:
                        pair_list.append(pos_list)
                        cvt = Delete_memo(set(l_t_b) - set(pos_list), pair)
                        if cvt:
                            if log: print(f"naked {n} : {pos} - {list(set(pos_list) - {pos})} = {idx} / {pair}")
                            return True
                    break
        
                for i in range(1, n):
                    if idx_list[n - i] < len(ltb_pos) - i:
                        loop = True
                        idx_list[n - i] += 1
                        if n - i + 1 in idx_list:
                            idx_list[n - i + 1] = idx_list[n - i] + 1
                        break

def start_protocol():
    os.system("cls")
    input(f"[{Fore.LIGHTGREEN_EX}#{Fore.RESET}] Press Enter to Start")

if __name__ == "__main__":
    start_protocol()

    SP, BS, SS = init()
    board = create_board()
    cases = Memo_Search()
    solved_pos = []
    pair_list = []
    log = True

    if log: 
        Apply_memo(cases)

    while (sum(board, [])).count(0):
        Changed_board = False
        for y in range(9):
            for x in range(9):
                if board[y][x] == 0:
                    pos = (y, x)
                    Changed_board = Solver(pos, (cases[pos]), ltb_Search(pos), log) or Changed_board

        if not Changed_board:
            if not log: 
                Apply_memo(cases)
            time.sleep(0.3)
            break

    
    Apply(solved_pos)

    print("---------------------------------")
    print("not solved\n" if(sum(board, [])).count(0) else "Complete!\n")
    print_board()
    input()
