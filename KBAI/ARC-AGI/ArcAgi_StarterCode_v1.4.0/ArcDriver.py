import json
import os.path

import numpy as np
import time

from ArcData import ArcData
from ArcProblem import ArcProblem
from ArcSet import ArcSet
from ArcAgent import ArcAgent

def run_training_data(agent: ArcAgent, arc_problems: list[ArcProblem]) -> dict[ArcProblem, tuple[bool, list]]:
    """
    Run each training problem with the test output included so the agent can
    test if they are getting the correct response.
    """
    train_ans_dict: dict[ArcProblem, tuple[bool, list]] = dict()
    for trn_problem in arc_problems:
        start_time = time.perf_counter()
        preds: list[np.ndarray] = agent.make_predictions(trn_problem)
        end_time = time.perf_counter()
        elapsed_ms = (end_time - start_time) * 1000

        print(
            trn_problem.problem_name(),
            f"{elapsed_ms:.3f} ms"
        )
        correct = False

        if len(preds) <= 3:
            for prediction in preds:
                answer = trn_problem.test_set().get_output_data().data()
                correct = np.array_equal(answer, prediction)
                if correct: break

        # # store the problem_set and whether it was correctly solved
        train_ans_dict[trn_problem] = (correct, preds)

    return train_ans_dict

def load_arc_problems(path: str, problem_data: list[str]) -> list[ArcProblem]:
    problems: list[ArcProblem] = list()
    for problem_name in problem_data:
        with open(os.path.join(path, problem_name)) as p:
            flat_data: dict[str, dict] = json.load(p)
            # convert the data into ArcData (i.e. numpy.ndarray data)
            trn_data: list[ArcSet] = list()
            for dt in flat_data['train']:
                d_input = ArcData(np.array(dt['input']))
                d_output = ArcData(np.array(dt['output']))
                trn_set: ArcSet = ArcSet(arc_input=d_input, arc_output=d_output)
                trn_data.append(trn_set)

            tst_data: list[ArcSet] = list()
            for tst in flat_data['test']:
                t_input = ArcData(np.array(tst['input']))
                t_output = ArcData(np.array(tst['output']))
                tst_set: ArcSet = ArcSet(arc_input=t_input, arc_output=t_output)
                tst_data.append(tst_set)

            arc_problem = ArcProblem(problem_name[:-5], trn_data, tst_data[0])

            # # there should only be one test in the test data
            problems.append(arc_problem)

    return problems


if __name__ == "__main__":

    # milestone_groups = ["E"]
    milestone_groups = ["B","C","D","E"]

    arc_milestone_problems = []
    problem_groups = {}

    for milestone_group in milestone_groups:

        milestone_path = os.path.join(
            "Milestones",
            milestone_group,
        )

        milestone_data = os.listdir(milestone_path)

        milestone_problems = load_arc_problems(
            milestone_path,
            milestone_data,
        )

        arc_milestone_problems.extend(
            milestone_problems
        )

        for problem in milestone_problems:
            problem_groups[problem.problem_name()] = milestone_group

    target_problem = ""  # Set to a problem name, or leave blank for all.

    if target_problem.strip():
        target = target_problem.strip()
        arc_milestone_problems = [
            problem for problem in arc_milestone_problems
            if problem.problem_name() == target
        ]
        if not arc_milestone_problems:
            raise ValueError(f"Problem not found: {target}")

    arc_agent = ArcAgent()
    milestone_data_set = run_training_data(arc_agent, arc_milestone_problems)
    # arc_agent: ArcAgent = ArcAgent()

    # milestone_data_set = run_training_data(
    #     arc_agent,
    #     arc_milestone_problems,
    # )

# DEBUG TO_REMOVE
    # arc_agent: ArcAgent = ArcAgent()

    # target_problem = "22d5ba1b"

    # arc_milestone_problems = [
    #     problem
    #     for problem in arc_milestone_problems
    #     if problem.problem_name() == target_problem
    # ]

    # milestone_data_set = run_training_data(
    #     arc_agent,
    #     arc_milestone_problems,
    # )
# DEBUG TO_REMOVE
    milestone_file = open(
        "Milestone_Results.csv",
        "w",
    )

    milestone_file.write(
        "Problem Name, Correct, Correct Answer, Prediction 1, Prediction 2, Prediction 3\n"
    )

    current_group = None

    for m_answer_set in milestone_data_set.keys():

        problem_group = problem_groups[
            m_answer_set.problem_name()
        ]

        if problem_group != current_group:

            if current_group is not None:
                milestone_file.write("\n")

            milestone_file.write(
                f"--- Milestone {problem_group} ---\n"
            )

            current_group = problem_group


        m_correct, predictions = milestone_data_set[
            m_answer_set
        ]

        m_cor_ans = (
            m_answer_set
            .test_set()
            .get_output_data()
            .data()
            .tolist()
        )

        milestone_file.write(
            f"{m_answer_set.problem_name()},"
            f"{m_correct},"
            f'"{m_cor_ans}",'
        )

        if len(predictions) == 0:
            milestone_file.write("empty\n")
            continue

        for idx, pred in enumerate(
            predictions,
            1,
        ):

            if len(predictions) == idx:
                milestone_file.write(
                    f'"{pred.tolist()}"\n'
                )
            else:
                milestone_file.write(
                    f'"{pred.tolist()}",'
                )

    milestone_file.close()