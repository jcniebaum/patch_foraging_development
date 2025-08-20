import sys
import io
import csv
import pandas
import os

# true column names
# success	trial_type	trial_index	time_elapsed	internal_node_id    date	subject_type    last_commit
# subj_ID/prolific_ID	completion_code	order_num	first_travel_task	rt	responses	view_history	stimulus
# key_press	phase	round	experiment_time	round_duration	travel_duration	task_time	is_practice
# MSIT_trial_type	MSIT_trial_duration	MSIT_fixation_duration	MSIT_feedback_duration	correct_response
# correct	MSIT_is_missed	MSIT_trial_num	num_missed	MSIT_consecutive_misses	MSIT_attention_check_missed_count
# MSIT_attention_circle_presented	timestamp_start	apples_on	timestamp_end	decision	practice_type
# harvest_travel_message	overall_round	travel_task	choice_duration	harvest_duration	choice_iti
# too_slow_duration	reward_type	start_reward_noise	start_reward_mean	depletion	depletion_rate_distr
# depletion_rate_alpha	depletion_rate_beta	depletion_rate_mean	harvest_key	travel_key	is_missed
# patch_n_harvests	force_stay_first_harvest	effort_level	reward	patch_internal_reward
# foraging_points	total_points_this_tree	total_harvested	num_presses1	choice_idxs
# incor_questions	button_pressed	question_order

subject_id = None

NBACK_HEADER = lambda: ['trial_type', 'trial_index', 'time_elapsed', 'experiment_time', 'internal_node_id',
    'date', 'subject_type', 'last_commit', subject_id, 'completion_code', 'first_travel_task', 'rt',
    'key_press', 'phase', 'round', 'round_duration', 'travel_duration',
    'task_time', 'is_practice', 'order_num', 'n_back', 'trial_identity',
    'trial_identity2', 'target', 'wm', 'lure', 'lure_m_distance', 'lure_m',
    'lure_distance', 'present_upper', 'letter_presented', 'correct_response',
    'correct', 'is_missed', 'lm_trial_num', 'lm_trial_duration',
    'lm_fixation_duration', 'feedback_duration', 'num_missed']

NBACK_AUTOMATICITY_HEADER = lambda: ['trial_type', 'trial_index', 'time_elapsed',
    'date', 'subject_type', 'last_commit', subject_id, 'completion_code', 'order_num', 'first_travel_task', 'rt',
    'key_press', 'phase',  'is_missed', 'present_upper', 'letter_presented', 'correct_response',
    'correct', 'lm_trial_num', 'lm_trial_duration', 'stimulus_type', 'automaticity_trial_num',
    'automaticity_trial_duration', 'automaticity_letter_duration', 'automaticity_response_duration',
    'automaticity_wait_duration', 'automaticity_fixation_duration', 'num_incorrect_and_missed']

AUTOMATICITY_POSITION_HEADER = lambda: ['trial_type', 'trial_index', 'time_elapsed',
    'date', 'subject_type', 'last_commit', subject_id, 'completion_code', 'order_num', 'first_travel_task', 'rt',
    'key_press', 'phase',  'is_missed', 'present_upper', 'letter_presented', 'correct_response',
    'correct', 'stimulus_type', 'num_incorrect_and_missed', 'automaticity_position_trial_num',
    'automaticity_position_trial_duration', 'automaticity_position_letter_duration', 
    'automaticity_position_response_duration', 'automaticity_position_blank_duration',
    'automaticity_position_fixation_duration', 'automaticity_position_participant_response']

MSIT_HEADER = lambda: ['trial_type', 'trial_index', 'time_elapsed', 'internal_node_id',
                'date', 'subject_type', 'last_commit', subject_id, 'completion_code', 'order_num', 'first_travel_task', 'rt',
                'key_press', 'phase', 'round', 'experiment_time', 'round_duration', 'travel_duration',
                'task_time', 'is_practice', 'MSIT_trial_type', 'MSIT_trial_duration', 'MSIT_fixation_duration',
                'MSIT_feedback_duration', 'correct_response', 'correct', 'MSIT_is_missed', 'MSIT_trial_num',
                'num_missed', 'MSIT_consecutive_misses', 'MSIT_attention_check_missed_count',
                'MSIT_attention_circle_presented', 'timestamp_start', 'timestamp_end',
                'overall_round', 'travel_task', 'effort_level']

BUTTON_PRESSING_HEADER = lambda: ['trial_type', 'trial_index', 'time_elapsed', 'internal_node_id',
    'date', 'subject_type', subject_id, 'last_commit', 'completion_code', 'first_travel_task', 'rt',
    'key_press', 'phase', 'round', 'experiment_time', 'percent_max_press', 'round', 'round_duration', 'travel_duration',
    'task_time', 'is_practice', 'order_num', 'practice_type', 'percent_max_press',
    'press_key', 'hold_keys', 'button_press_trial_type', 'req_presses', 'num_presses',
    'bp_time_elapsed', 'bp_complete_time', 'keys_held']

FORAGING_HEADER = lambda: ['trial_type', 'trial_index', 'time_elapsed', 'experiment_time', 'internal_node_id',
                   'date', 'subject_type', 'last_commit', subject_id, 'completion_code', 'first_travel_task', 'rt',
                   'key_press', 'phase', 'timestamp_start', 'timestamp_key_pressed', 'apples_on', 'timestamp_end',
                   'decision', 'order_num', 'is_practice', 'practice_type', 'round', 'travel_task',
                   'round_duration', 'travel_duration', 'choice_duration', 'harvest_duration', 'choice_iti',
                   'too_slow_duration', 'reward_type', 'start_reward_noise', 'start_reward_mean', 
                   'depletion', 'depletion_rate_distr', 'depletion_rate_alpha', 'depletion_rate_beta', 'depletion_rate_mean',
                   'harvest_key', 'travel_key', 'is_missed', 'patch_n_harvests', 'force_stay_first_harvest',
                   'effort_level', 'reward', 'patch_internal_reward', 'foraging_points',
                   'total_points_this_tree', 'total_harvested']


def split_and_write(row, writer, is_button_pressing=False):
    # Split the row into separate rows and write each one.
    comma_fields = [field for field in row if ',' in field]
    if is_button_pressing:
        # keys_held and hold_keys fields do not get split normally
        if row[-1] in comma_fields:
            comma_fields.remove(row[-1])
        if row[-7] in comma_fields:
            comma_fields.remove(row[-7])
    if comma_fields == []:
        # Row doesn't need to be split
        writer.writerow(row)
    else:
        keys_held_list = []
        if is_button_pressing:
            # Special case to handle the keys_held field since it has commas
            # Change a,b,c,d,e,a,b,c,d,e,etc. to just a,b,c,d,e
            keys_held_list = row[-1].split('&')[:-1]
        num_rows = max([field.count(',') + 1 for field in comma_fields])
        for i in range(num_rows):
            # Split the row
            new_row = [(x.split(',')[min(i, len(x.split(',')) - 1)] if x in comma_fields else x) for x in row]
            if is_button_pressing:
                # keys_held field
                new_row[-1] = '' if keys_held_list == [] else keys_held_list[i].strip(', ')
                # hold_keys field
                new_row[-7] = row[-7]
            writer.writerow(new_row)


def process_file(file_name):
    # Open file and convert from json if needed
    dot_index = -4
    csv_file = None
    if file_name.endswith('.json'):
        json_file = pandas.read_json(file_name)
        csv_file = json_file.to_csv(csv_file).splitlines()
        dot_index = -5
    else:
        csv_file = open(file_name, 'r')
    reader = csv.reader(csv_file)

    # Create variables
    nback_csv = None
    nback_indices = []
    nback_writer = None
    nback_automaticity_csv = None
    nback_automaticity_indices = []
    nback_automaticity_writer = None
    automaticity_position_csv = None
    automaticity_position_indices = []
    automaticity_position_writer = None
    MSIT_csv = None
    MSIT_indices = []
    MSIT_writer = None
    button_pressing_csv = None
    button_pressing_indices = []
    button_pressing_writer = None
    foraging_csv = None
    foraging_indices = []
    foraging_writer = None

    # Save header row
    header_row = reader.__next__()
    trial_type_index = header_row.index('trial_type')
    # Get name of subject ID field
    global subject_id
    if 'prolific_ID' in header_row:
        subject_id = 'prolific_ID'
    elif 'student_ID' in header_row:
        subject_id = 'student_ID'
    else:
        subject_id = 'subj_ID'

    for row in reader:
        # Split the row into multiple rows and write to the new files
        if row[trial_type_index] == 'lm':
            if nback_indices == []:
                # Create file and indices for nback data
                nback_indices = [header_row.index(x) for x in NBACK_HEADER() 
                    if x in header_row]
                nback_csv = open(file_name[:dot_index] + '_nback.csv', 'w')
                nback_writer = csv.writer(nback_csv)
                nback_writer.writerow([header_row[i] for i in nback_indices])
            split_and_write([row[i].replace('[', '').replace(']', '').replace('\'', '') 
                for i in nback_indices], nback_writer)

        elif row[trial_type_index] == 'automaticity':
            if nback_automaticity_indices == []:
                # Create file and indices for automaticity data
                nback_automaticity_indices = [header_row.index(x) for x in NBACK_AUTOMATICITY_HEADER()
                                 if x in header_row]
                nback_automaticity_csv = open(file_name[:dot_index] + '_nback_automaticity.csv', 'w')
                nback_automaticity_writer = csv.writer(nback_automaticity_csv)
                nback_automaticity_writer.writerow([header_row[i] for i in nback_automaticity_indices])
            split_and_write([row[i].replace('[', '').replace(']', '').replace('\'', '')
                             for i in nback_automaticity_indices], nback_automaticity_writer)

        elif row[trial_type_index] == 'automaticity-position':
            if automaticity_position_indices == []:
                # Create file and indices for automaticity position data
                automaticity_position_indices = [header_row.index(x) for x in AUTOMATICITY_POSITION_HEADER()
                                 if x in header_row]
                automaticity_position_csv = open(file_name[:dot_index] + '_automaticity_position.csv', 'w')
                automaticity_position_writer = csv.writer(automaticity_position_csv)
                automaticity_position_writer.writerow([header_row[i] for i in automaticity_position_indices])
            split_and_write([row[i].replace('[', '').replace(']', '').replace('\'', '')
                             for i in automaticity_position_indices], automaticity_position_writer)

        elif row[trial_type_index] == 'MSIT':
            if MSIT_indices == []:
                # Create file and indices for MSIT data
                MSIT_indices = [header_row.index(x) for x in MSIT_HEADER() 
                    if x in header_row]
                MSIT_csv = open(file_name[:dot_index] + '_MSIT.csv', 'w')
                MSIT_writer = csv.writer(MSIT_csv)
                MSIT_writer.writerow([header_row[i] for i in MSIT_indices])
            split_and_write([row[i].replace('[', '').replace(']', '').replace('\'', '') 
                for i in MSIT_indices], MSIT_writer)

        elif row[trial_type_index] == 'button-pressing':
            if button_pressing_indices == []:
                # Create file and indices for button pressing data
                button_pressing_indices = [header_row.index(x) for x in BUTTON_PRESSING_HEADER()
                    if x in header_row]
                button_pressing_csv = open(file_name[:dot_index] + '_button_pressing.csv', 'w')
                button_pressing_writer = csv.writer(button_pressing_csv)
                button_pressing_writer.writerow([header_row[i] for i in button_pressing_indices])
            # Button pressing case uses the '&' symbol to split the keys_held field
            split_and_write([row[i].replace(']]', '&').replace('[', '').replace(']', '').replace('\'', '') 
                for i in button_pressing_indices], button_pressing_writer, is_button_pressing=True)

        elif row[trial_type_index] == 'foraging':
            if foraging_indices == []:
                # Create file and indices for foraging data
                foraging_indices = [header_row.index(x) for x in FORAGING_HEADER()
                    if x in header_row]
                foraging_csv = open(file_name[:dot_index] + '_foraging.csv', 'w')
                foraging_writer = csv.writer(foraging_csv)
                foraging_writer.writerow([header_row[i] for i in foraging_indices])

            if subject_id == 'prolific_ID':
                # Filter out the bad rows caused by bug in Prolific branch code
                rt_values = row[header_row.index('rt')].split(',')
                is_missed_values = row[header_row.index('is_missed')].split(',')
                rt_none_indices = [i for i in range(len(rt_values)) 
                    if rt_values[i].strip() == 'None']
                is_missed_false_indices = [i for i in range(len(is_missed_values)) 
                    if is_missed_values[i].strip() == 'False']
                # The bad rows are ones where rt = None but is_missed = False
                bad_indices = [i for i in rt_none_indices if i in is_missed_false_indices]
                filtered_row = []
                for field in row:
                    new_field = field
                    if ',' in field and len(field.split(',')) == len(is_missed_values):
                        # The field has the same number of items as the rt/is_missed fields
                        new_field = field.split(',')
                        # Keep only the items not at the indices of bad rows
                        new_field = [new_field[i] for i in range(len(new_field)) 
                            if i not in bad_indices]
                        new_field = ','.join(new_field)
                    filtered_row.append(new_field)
                row = filtered_row

            split_and_write([row[i].replace('[', '').replace(']', '').replace('\'', '') 
                for i in foraging_indices], foraging_writer)

    if nback_csv is not None:
        nback_csv.close()
    if nback_automaticity_csv is not None:
        nback_automaticity_csv.close()
    if automaticity_position_csv is not None:
        automaticity_position_csv.close()
    if MSIT_csv is not None:
        MSIT_csv.close()
    if button_pressing_csv is not None:
        button_pressing_csv.close()
    if foraging_csv is not None:
        foraging_csv.close()
    if isinstance(csv_file, io.TextIOWrapper):
        csv_file.close()

if __name__ == '__main__':
    arg_name = sys.argv[1]
    if arg_name.endswith('.json') or arg_name.endswith('.csv'):
        # Process a single file
        process_file(arg_name)
    else:
        # Process a directory of .json files
        path_name = os.path.relpath(arg_name)
        for f in os.listdir(path_name):
            if f.endswith('.json') or f.endswith('.csv'):
                process_file(path_name + '/' + f)
