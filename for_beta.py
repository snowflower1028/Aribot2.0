import csv


def csv_read():
    with open('data/functionCnt.csv', 'r', encoding='utf-8') as f:
        rdr = csv.reader(f)
        res = {}
        for line in rdr:
            res[line[0]] = line[1]
    return res


def csv_update(function_used):
    current_data = csv_read()
    try:
        temp = int(current_data[function_used])
        temp += 1
        current_data[function_used] = str(temp)
    except IndexError:
        print(f"통계 저장 중 오류 발생, {function_used}의 수치 1로 저장")
        current_data[function_used] = str(1)
    except Exception as e:
        print(f"오류 발생: {e}")

    with open('data/functionCnt.csv', 'w', encoding='utf-8', newline='') as f:
        wr = csv.writer(f)
        for row in current_data:
            new_line = [row, current_data[row]]
            wr.writerow(new_line)
