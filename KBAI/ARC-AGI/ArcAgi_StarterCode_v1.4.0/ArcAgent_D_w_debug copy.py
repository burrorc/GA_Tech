from dataclasses import dataclass

import numpy as np

from ArcProblem import ArcProblem
from ArcData import ArcData
from ArcSet import ArcSet
from ArcDebug import ArcDebugger


DIRECTIONS = {
    "up": (-1, 0),
    "down": (1, 0),
    "left": (0, -1),
    "right": (0, 1),
    "upper_left": (-1, -1),
    "upper_right": (-1, 1),
    "lower_left": (1, -1),
    "lower_right": (1, 1),
}


@dataclass
class Shape:
    id: int
    object_id: str
    parent_grid_id: str
    color: int
    cells: list[tuple[int, int]]
    pattern: np.ndarray
    top: int
    bottom: int
    left: int
    right: int
    height: int
    width: int
    is_hollow: bool
    region_id: str | None = None


@dataclass
class ProblemAnalysis:
    input_grid: np.ndarray
    output_grid: np.ndarray
    input_grid_analysis: dict
    output_grid_analysis: dict
    input_shapes: list[Shape]
    output_shapes: list[Shape]
    input_regions: list[dict]
    output_regions: list[dict]
    input_relationships: list[dict]
    output_relationships: list[dict]
    input_object_relationships: list[dict]
    output_object_relationships: list[dict]
    input_output_object_relationships: list[dict]
    input_output_transformations: list[dict]
    grid_transformations: list[dict]
    region_combo_transformations: list[dict]
    color_mappings: list[dict]


class ArcAgent:
    def __init__(self):
        """
        You may add additional variables to this init method. Be aware that it gets called only once
        and then the make_predictions method will get called several times.
        """
        self.debugger = ArcDebugger(self)  
        pass

    
    def make_predictions(self, arc_problem: ArcProblem) -> list[np.ndarray]:
        """
        Write the code in this method to solve the incoming ArcProblem.
        Your agent will receive 1 problem at a time.

        You can add up to THREE (3) the predictions to the
        predictions list provided below that you need to
        return at the end of this method.

        In the Autograder, the test data output in the arc problem will be set to None
        so your agent cannot peek at the answer (even on the public problems).

        Also, if you return more than 3 predictions in the list it
        is considered an ERROR and the test will be automatically
        marked as INCORRECT.
        """
       
        # predictions: list[np.ndarray] = [
        #     np.array([[0, 0, 5], [0, 0, 5], [0, 5, 0]])
        # ]
        predictions: list[np.ndarray] = []

        training_sets = arc_problem.training_set()
        

        training_analyses = []
        training_change_candidates = []

        count = 1

        for training_set in training_sets:
            analysis = self.analyze_problem(training_set, count)
            training_analyses.append(analysis)
            change_candidates = self.get_change_candidates(
                analysis,
                count,
            )
            training_change_candidates.append(change_candidates)
            # DEBUG TO_REMOVE

            self.debugger.debug_training_analysis(analysis,change_candidates,count)
                        
            # DEBUG TO_REMOVE
            

            count += 1

        validated_changes = self.validate_change_candidates(training_change_candidates)
        # DEBUG TO_REMOVE

        self.debugger.debug_validated_changes(validated_changes)

        # DEBUG TO_REMOVE


        '''
        The next 2 lines are only an example of how to populate the predictions list.
        This will just be an empty answer the size of the input data;
        delete it before you start adding your own predictions.
        '''
        test_grid = arc_problem.test_set().get_input_data().data()
        test_shapes = self.identify_shapes(test_grid, "test_grid")
        validated_solution_exists = len(validated_changes) > 0
        fallback_prediction = None

        if validated_solution_exists:
            my_predictions = self.apply_validated_changes(test_grid, test_shapes, validated_changes)
        # 
        else:
            # The test output is hidden, so only the input-side fields are populated.
            test_analysis = ProblemAnalysis(
                input_grid=test_grid,
                output_grid=None,
                input_grid_analysis={},
                output_grid_analysis={},
                input_shapes=test_shapes,
                output_shapes=[],
                input_regions=[],
                output_regions=[],
                input_relationships=[],
                output_relationships=[],
                input_object_relationships=[],
                output_object_relationships=[],
                input_output_object_relationships=[],
                input_output_transformations=[],
                grid_transformations=[],
                region_combo_transformations=[],
                color_mappings=[],
            )

            fallback_prediction = self.predict_with_cell_rule_fallback(
                training_analyses,
                test_analysis,
            )

            if fallback_prediction is not None:
                my_predictions = fallback_prediction
            else:
                my_predictions = self. apply_validated_changes(test_grid, test_shapes, validated_changes)

        # PUT DEBUG stuff back here            

        predictions.append(my_predictions)
        # output = np.zeros_like(arc_problem.test_set().get_input_data().data())
        # predictions.append(output)

        return predictions

    def analyze_problem(self, training_set: ArcSet, count: int) -> ProblemAnalysis:
        input_grid = training_set.get_input_data().data()
        output_grid = training_set.get_output_data().data()

        input_grid_id = "input_grid_" + str(count)
        output_grid_id = "output_grid_" + str(count)

        input_grid_analysis = self.analyze_grid(input_grid, input_grid_id, "full")
        output_grid_analysis = self.analyze_grid(output_grid, output_grid_id, "full")
        input_shapes = self.identify_shapes(input_grid, input_grid_id)
        output_shapes = self.identify_shapes(output_grid, output_grid_id)
        input_relationships = self.get_object_grid_relationships(input_grid, input_shapes)
        output_relationships = self.get_object_grid_relationships(output_grid, output_shapes)
        input_regions = self.get_grid_regions(input_grid, input_grid_id, input_shapes, input_relationships)
        output_regions = self.get_grid_regions(output_grid, output_grid_id, output_shapes, output_relationships)
        self.get_shape_regions(input_shapes, input_regions)
        self.get_shape_regions(output_shapes, output_regions)
        input_object_relationships = self.get_object_to_object_relationships(input_shapes)
        output_object_relationships = self.get_object_to_object_relationships(output_shapes)
        input_output_object_relationships = self.get_object_to_object_relationships(input_shapes, output_shapes)
        input_output_transformations = self.get_input_output_transformations(
            input_shapes, output_shapes, input_object_relationships, input_output_object_relationships, input_grid, output_grid
        )
        grid_transformations = self.get_grid_transformations(
            input_grid,
            output_grid,
            input_grid_analysis,
            output_grid_analysis,
            input_shapes,
            output_shapes,
            input_output_transformations,
        )
        region_combo_transformations = []
        if len(input_regions) == 2:
            region1 = self.get_region_grid(input_grid, input_regions[0])
            region2 = self.get_region_grid(input_grid, input_regions[1])
            region_combo_transformations = self.get_region_combo_transformations(region1, region2, output_grid)
        color_mappings = self.get_color_mappings(input_grid, output_grid)

        return ProblemAnalysis(
            input_grid=input_grid,
            output_grid=output_grid,
            input_grid_analysis=input_grid_analysis,
            output_grid_analysis=output_grid_analysis,
            input_shapes=input_shapes,
            output_shapes=output_shapes,
            input_regions=input_regions,
            output_regions=output_regions,
            input_relationships=input_relationships,
            output_relationships=output_relationships,
            input_object_relationships=input_object_relationships,
            output_object_relationships=output_object_relationships,
            input_output_object_relationships=input_output_object_relationships,
            input_output_transformations=input_output_transformations,
            grid_transformations=grid_transformations,
            region_combo_transformations=region_combo_transformations,
            color_mappings=color_mappings,
        )

    def print_frame(self, frame: dict, label: str = "", file=None):
        if file is None:
            with open("debug_output.txt", "a") as debug_file:
                self.print_frame(frame, label, file=debug_file)
            return

        if label:
            print(label, file=file)

        for key, value in frame.items():
            print(f"{key} = {value}", file=file)

    def get_region_grid(self, grid: np.ndarray, region: dict) -> np.ndarray:
        return grid[region["parent_top"]:region["parent_bottom"] + 1,
            region["parent_left"]:region["parent_right"] + 1]

    def find_sig_region_groups(self, input_grid: np.ndarray, regions: list[dict]) -> list[dict]:
        completions = []

        row_starts = sorted(set( region["parent_top"] for region in regions))

        column_starts = sorted(set(region["parent_left"] for region in regions))

        region_lookup = {(region["parent_top"], region["parent_left"]): region for region in regions}

        transforms = [["same", "flipped_h"], ["flipped_v", "rotation_180"]]

        for row in range(len(row_starts) - 1):
            for column in range(len(column_starts) - 1):

                quad = [[region_lookup.get((row_starts[row], column_starts[column])),
                        region_lookup.get((row_starts[row], column_starts[column + 1]))],
                    [region_lookup.get((row_starts[row + 1], column_starts[column])),
                        region_lookup.get((row_starts[row + 1], column_starts[column + 1]))]]

                if any(region is None for region_row in quad for region in region_row):
                    continue

                grids = [[self.get_region_grid(input_grid, quad[r][c])
                        for c in range(2)] for r in range(2)]

                shapes = {grids[r][c].shape for r in range(2) for c in range(2)}

                if (len(shapes) != 1):
                    continue

                empty = []
                
                for r in range(2):
                    for c in range(2):
                        unique_colors = np.unique(grids[r][c])

                        if (len(unique_colors) == 1):
                            empty.append((r, c))

                if (len(empty) != 1):
                    continue


                missing_row, missing_column = empty[0]

                for source_row in range(2):
                    for source_column in range(2):

                        if ((source_row, source_column) == (missing_row, missing_column)):
                            continue

                        source_transform = transforms[source_row][source_column]

                        standard = self.apply_grid_transform(grids[source_row][source_column],source_transform)

                        valid = True

                        for check_row in range(2):
                            for check_column in range(2):
                                if ((check_row, check_column) == (missing_row, missing_column)):
                                    continue

                                expected = self.apply_grid_transform(standard,transforms[check_row][check_column])

                                if not np.array_equal(expected,grids[check_row][check_column]):
                                    valid = False

                        if valid:
                            completions.append({
                                "region": quad[missing_row][missing_column],
                                "grid": self.apply_grid_transform(
                                    standard,
                                    transforms[missing_row][missing_column]
                                )})
                            break

                    if valid:
                        break

        return completions


    def apply_sig_region_groups(self, input_grid: np.ndarray, regions: list[dict]) -> np.ndarray:
        output_grid = input_grid.copy()

        sig_regions = self.find_sig_region_groups(input_grid,regions)

        for sig_region in sig_regions:
            region = sig_region["region"]
            grid = sig_region["grid"]

            output_grid[region["parent_top"]:region["parent_bottom"] + 1,
                region["parent_left"]:region["parent_right"] + 1] = grid

        return output_grid

    def get_region_combo_transformations(self, region1:np.ndarray, region2:np.ndarray, output_grid: np.ndarray) -> list[dict]:
        transformations = []
        possible_transforms = [("same", lambda grid: self.apply_grid_transform(grid, "same")),("flipped_h", lambda grid: self.apply_grid_transform(grid, "flipped_h")),
        ("flipped_v", lambda grid: self.apply_grid_transform(grid, "flipped_v")),("rotation_90", lambda grid: self.apply_grid_transform(grid, "rotation_90")),
        ("rotation_180", lambda grid: self.apply_grid_transform(grid, "rotation_180")), ("rotation_270", lambda grid: self.apply_grid_transform(grid, "rotation_270"))]

        if region1.shape != output_grid.shape:
            return transformations

        output_colors = np.unique(output_grid)
        non_background_colors = []
        for color in output_colors:
            if color != 0:
                non_background_colors.append(int(color))

        if(len(non_background_colors) !=1):
            return transformations

        output_color = non_background_colors[0]
        
        for transformation_name, transformation_function in possible_transforms:
            transformed2 = transformation_function(region2)

            if transformed2.shape != region1.shape:
                continue

            filled1 = region1 !=0
            filled2 = transformed2 !=0

            calculations = { "union": np.logical_or(filled1, filled2),"intersection": np.logical_and(filled1, filled2),
                    "a_minus_b": np.logical_and(filled1, np.logical_not(filled2)),"b_minus_a": np.logical_and(filled2, np.logical_not(filled1)),
                    "xor": np.logical_xor(filled1, filled2),"both_empty": np.logical_and(np.logical_not(filled1),np.logical_not(filled2) )}

            for cal_name, result in calculations.items():
                generated_result = np.zeros(output_grid.shape, dtype=int)
                generated_result[result] = output_color

                if(np.array_equal(generated_result, output_grid)):
                    transformations.append({"transformation_type": "grid", "transformation": "region_combo",
                    "region2_transformation": transformation_name,"operation": cal_name,"output_color": output_color})

        return transformations

    def get_color_mappings(self, input_grid: np.ndarray, output_grid: np.ndarray)-> list[dict]:
        mappings = []
        # i dunno what I'm gonna do here, this will only work when grids are same size

        if input_grid.shape != output_grid.shape:
            return mappings
        
        input_colors = np.unique(input_grid)

        for color in input_colors:
            # ignore backgournd
            if color == 0:
                continue

            output_colors = output_grid[input_grid == color]
            unique_output_colors = np.unique(output_colors)

            if(len(unique_output_colors) == 1):
                output_color = unique_output_colors[0]

                if color != output_color:
                    mappings.append({"from_color": int(color), "to_color": int(output_color)})

        return mappings


    def find_color_key_mappings(self,input_grid: np.ndarray,input_shapes: list[Shape],main_shape: Shape | None = None) -> list[dict[int, int]]:

        if main_shape is None:
            main_shape = self.get_shape_by_reference(input_shapes,"largest")

        if main_shape is None:
            return []

        main_grid = input_grid[main_shape.top:main_shape.bottom + 1, main_shape.left:main_shape.right + 1 ]

        main_colors = set()

        for color in np.unique(main_grid):
            if (color != 0):
                main_colors.add(int(color))

        key_cells = {}

        for row in range(input_grid.shape[0]):
            for column in range(input_grid.shape[1]):

                if (main_shape.top <= row <= main_shape.bottom and main_shape.left <= column <= main_shape.right):
                    continue

                color = int(input_grid[row, column])

                if (color == 0):
                    continue

                key_cells[(row, column)] = color

        if not key_cells:
            return []

        possible_mappings = []

        for dir_r, dir_c in DIRECTIONS.values():

            mappings = {}
            valid_pairs = 0
            valid_direction = True

            for position in sorted(key_cells):
                row, column = position

                neighbor = (row + dir_r, column + dir_c)

                if neighbor not in key_cells:
                    continue

                first_color = key_cells[position]
                second_color = key_cells[neighbor]

                first_in_main = first_color in main_colors
                second_in_main = second_color in main_colors



                if (first_in_main == second_in_main):
                    continue

                if first_in_main:
                    source_color = first_color
                    target_color = second_color
                else:
                    source_color = second_color
                    target_color = first_color

                if (source_color in mappings and mappings[source_color] != target_color):
                    valid_direction = False
                    break

                mappings[source_color] = target_color
                valid_pairs += 1

            if valid_direction and mappings:
                possible_mappings.append((valid_pairs, mappings))

        if not possible_mappings:
            return []

        max_pairs = max(pair_count for pair_count, mapping in possible_mappings)

        best_mappings = []

        for pair_count, mapping in possible_mappings:

            if (pair_count != max_pairs):
                continue

            if mapping not in best_mappings:
                best_mappings.append(mapping)


        if (len(best_mappings) != 1):
            return []

        return best_mappings




    def get_shape_by_reference(self, shapes: list[Shape], reference: str) -> Shape | None:
        if not shapes:
            return None
        
        if(reference == "single"):
            if(len(shapes)==1):
                return shapes[0]
        elif (reference == "largest"):
            largest_shape = shapes[0]
            largest_size = largest_shape.height * largest_shape.width
            largest_count = 1

            for shape in shapes[1:]:
                size = shape.height * shape.width

                if (size > largest_size):
                    largest_shape = shape
                    largest_size = size
                    largest_count = 1
                elif( size == largest_size):
                    largest_count += 1

            if largest_count == 1:
                return largest_shape
        elif(reference == "smallest"):
            smallest_shape = shapes[0]
            smallest_size = smallest_shape.height * smallest_shape.width
            smallest_count = 1

            for shape in shapes[1:]:
                size = shape.height * shape.width

                if (size < smallest_size):
                    smallest_shape = shape
                    smallest_size = size
                    smallest_count = 1
                elif (size == smallest_size):
                    smallest_count += 1

            if(smallest_count == 1):
                return smallest_shape

        return None


    def find_grid_rotation_flip_transformations(self, input_grid: np.ndarray,output_grid: np.ndarray,) -> list[dict]:
        transformations = []

        if np.array_equal(np.rot90(input_grid, 1), output_grid):
            transformations.append({"transformation_type": "grid", "transformation": "rotation_90"})
        if np.array_equal(np.rot90(input_grid, 2), output_grid):
            transformations.append({"transformation_type": "grid", "transformation": "rotation_180"})
        if np.array_equal(np.rot90(input_grid, 3), output_grid):
            transformations.append({"transformation_type": "grid", "transformation": "rotation_270"})
        if np.array_equal(np.flipud(input_grid), output_grid):
                    transformations.append({"transformation_type": "grid","transformation": "flipped_v"})

        flipped_h = np.fliplr(input_grid)

        if np.array_equal(flipped_h, output_grid):
            transformations.append({"transformation_type": "grid","transformation": "flipped_h"}) 
        if np.array_equal(np.rot90(flipped_h, 1), output_grid):
            transformations.append({ "transformation_type": "grid","transformation": "flipped_h_rotation_90"})
        if np.array_equal(np.rot90(flipped_h, 3), output_grid):
            transformations.append({"transformation_type": "grid","transformation": "flipped_h_rotation_270"})

        return transformations


    def find_copy_to_empty_half_transformations(self,input_grid: np.ndarray,output_grid: np.ndarray, ) -> list[dict]:
        transformations = []

        intra_grid_transform_names = ["same", "flipped_h", "flipped_v", "rotation_180"]
        
        if (input_grid.shape == output_grid.shape):
            height = input_grid.shape[0]
            width = input_grid.shape[1]


            if(height % 2 == 0):
                middle = height // 2

                input_top = input_grid[:middle, :]
                input_bottom = input_grid[middle:, :]

                output_top = output_grid[:middle, :]
                output_bottom = output_grid[middle:, :]
                if(np.all(input_top == 0) and np.array_equal(input_bottom, output_bottom)):
                    for transformation_name in intra_grid_transform_names:
                        transformed = self.apply_grid_transform(input_bottom, transformation_name)
                        if np.array_equal(transformed, output_top):
                            transformations.append(
                                {"transformation_type": "grid",
                                 "transformation": "copy_to_empty_half",
                                "axis": "horizontal", 
                                "source_side": "bottom","target_side": 
                                "top","copy_transformation": transformation_name})
                            break
                if(np.all(input_bottom == 0) and np.array_equal(input_top, output_top)):
                    for transformation_name in intra_grid_transform_names:
                        transformed = self.apply_grid_transform(input_top, transformation_name)
                        if np.array_equal(transformed, output_bottom):
                            transformations.append(
                                {"transformation_type": "grid",
                                 "transformation": "copy_to_empty_half",
                                "axis": "horizontal", 
                                "source_side": "top","target_side":
                               "bottom","copy_transformation": transformation_name})
                            break

            if (width % 2 == 0):
                middle = width // 2

                input_left = input_grid[:, :middle]
                input_right = input_grid[:,middle:]

                output_left = output_grid[:, :middle]
                output_right = output_grid[:,middle:]
                if(np.all(input_left == 0) and np.array_equal(input_right, output_right)):
                    for transformation_name in intra_grid_transform_names:
                        transformed = self.apply_grid_transform(input_right, transformation_name)
                        if np.array_equal(transformed, output_left):
                            transformations.append(
                                {"transformation_type": "grid",
                                 "transformation": "copy_to_empty_half",
                                "axis": "vertical", 
                                "source_side": "right",
                                "target_side": "left",
                                "copy_transformation": transformation_name})
                            
                            break
                if(np.all(input_right == 0) and np.array_equal(input_left, output_left)):
                    for transformation_name in intra_grid_transform_names:
                        transformed = self.apply_grid_transform(input_left, transformation_name)


                        if np.array_equal(transformed, output_right):
                            transformations.append(
                                {"transformation_type": "grid",
                                 "transformation": "copy_to_empty_half",
                                "axis": "vertical", 
                                "source_side": "left",
                                "target_side": "right",
                                "copy_transformation": transformation_name})
                            
                            break

        return transformations


    def find_crop_to_object_transformations(self,output_grid: np.ndarray,input_shapes: list[Shape], input_output_transformations: list[dict],) -> list[dict]:
       
        transformations = []
        input_shapes_map = {}

        for shape in input_shapes:
            input_shapes_map[shape.object_id] = shape

        for transformation in input_output_transformations:
            if transformation["transformation"] not in ("none", "color_change"):
                continue

            source_shape = input_shapes_map[transformation["source_id"]]

            object_reference = self.get_object_reference(source_shape,input_shapes)

            if object_reference is None:
                continue

            if (output_grid.shape[0] == source_shape.height and output_grid.shape[1] == source_shape.width):

                transformations.append({
                    "transformation_type": "grid",
                    "transformation": "crop_to_object",
                    "source_id": source_shape.object_id,
                    "object_reference": object_reference,
                })

        return transformations


    def find_crop_to_region_transformations(self,input_grid: np.ndarray, output_grid: np.ndarray,input_shapes: list[Shape],) -> list[dict]:
        transformations = []

        marker_colors = {}


        for shape in input_shapes:
            if(len(shape.cells) != 1):
                continue

            if shape.color not in marker_colors:
                marker_colors[shape.color] = []


            marker_colors[shape.color].append(shape)


        for marker_color, marker_shapes in marker_colors.items():

            if (len(marker_shapes) != 4):
                continue

            marker_rows = []
            marker_columns = []

            for shape in marker_shapes:
                marker_rows.append(shape.top)
                marker_columns.append(shape.left)

            unique_rows = sorted(set(marker_rows))
            unique_columns = sorted(set(marker_columns))

            if (len(unique_rows) != 2):
                continue


            if (len(unique_columns) != 2):
                continue

            top = unique_rows[0]
            bottom = unique_rows[1]
            left = unique_columns[0]
            right = unique_columns[1]

            expected_corners = {(top, left), (top, right),(bottom, left),(bottom, right)}
            actual_corners = set()

            for shape in marker_shapes:
                actual_corners.add((shape.top, shape.left))


            if actual_corners != expected_corners:
                continue

            interior_grid = input_grid[ top + 1:bottom,left + 1:right]
            interior_pattern = interior_grid != 0
            output_pattern = output_grid != 0

            if np.array_equal(interior_pattern, output_pattern):

                
                transformations.append({
                    "transformation_type": "grid",
                    "transformation": "crop_to_region",
                    "marker_reference": {
                        "count": 4,
                        "cell_count": 1,
                        "same_color": True,
                        "arrangement": "rectangle_corners",
                    },
                    "crop_area": "inside_markers",
                    "recolor_to": "marker_color",
                })
        return transformations


    def find_recolor_hollow_region_transformations( self, input_grid: np.ndarray,output_grid: np.ndarray,input_shapes: list[Shape]) -> list[dict]:
        transformations = []

        if (input_grid.shape != output_grid.shape):
            return transformations

        for shape in input_shapes:
            hollow_regions = self.get_hollow_regions(input_grid,shape,)
            hollow_cells = set()

            for region in hollow_regions:
                for row, column in region:
                    hollow_cells.add((row, column))


            hollow_output_colors = set()

            for row, column in hollow_cells:
                hollow_output_colors.add(int(output_grid[row, column]))


            exterior_output_colors = set()

            for row in range(input_grid.shape[0]):
                for column in range(input_grid.shape[1]):
                    if (input_grid[row, column] != 0):
                        continue

                    if (row, column) in hollow_cells:
                        continue

                    exterior_output_colors.add(int(output_grid[row, column]))


            if (len(hollow_output_colors) != 1):
                continue

            if (len(exterior_output_colors) != 1):
                continue

            hollow_color = next(iter(hollow_output_colors))
            exterior_color = next( iter(exterior_output_colors))

            if(len(hollow_regions) == 0):
                continue

            generated_grid = input_grid.copy()


            generated_grid[generated_grid == 0] = exterior_color

            for region in hollow_regions:
                for row, column in region:
                    generated_grid[row,column] = hollow_color

            if not np.array_equal(generated_grid,output_grid):
                continue

            transformations.append({
                "transformation_type": "grid",
                "transformation": "recolor_hollow_region",
                "source_color": shape.color,
                "hollow_color": hollow_color,
                "exterior_color": exterior_color
            })


        return transformations


    def find_recolor_hollow_object_transformations(self,input_grid: np.ndarray,output_grid: np.ndarray,input_shapes: list[Shape],) -> list[dict]:
        
        transformations = []


        if (input_grid.shape == output_grid.shape):

            changed_cells = input_grid != output_grid

            if np.any(changed_cells):

                source_colors = np.unique( input_grid[changed_cells])

                target_colors = np.unique(output_grid[changed_cells])

                if (len(source_colors) == 1 and len(target_colors) == 1):

                    source_color = int(source_colors[0])
                    target_color = int(target_colors[0])


                    generated_grid = input_grid.copy()

                    for shape in input_shapes:
                        if( shape.color != source_color):
                            continue

                        if not shape.is_hollow:
                            continue

                        for row, column in shape.cells:
                            generated_grid[row, column] = target_color

                    if np.array_equal(generated_grid,output_grid):
                        transformations.append({
                            "transformation_type": "grid",
                            "transformation": "recolor_hollow_object",
                            "source_color": source_color,
                            "target_color": target_color,
                        })

        return transformations


    def get_grid_transformations(self, input_grid:np.ndarray, output_grid:np.ndarray, input_grid_analysis: dict, output_grid_analysis: dict, 
                                 input_shapes: list[Shape], output_shapes: list[Shape],
                                 input_output_transformations)-> list[dict]:
        transformations = []
        input_shapes_map = {}
        output_shapes_map = {}

        
        transformations.extend(self.find_grid_rotation_flip_transformations(input_grid,output_grid))

        transformations.extend(self.find_copy_to_empty_half_transformations(input_grid,output_grid))


        for shape in input_shapes:
            input_shapes_map[shape.object_id] = shape

        for shape in output_shapes:
            output_shapes_map[shape.object_id] = shape


        transformations.extend( self.find_crop_to_object_transformations(output_grid,input_shapes,input_output_transformations))
        transformations.extend(self.find_crop_to_region_transformations(input_grid,output_grid,input_shapes))


        transformations.extend(self.find_recolor_hollow_region_transformations(input_grid,output_grid,input_shapes))

        transformations.extend(self.find_recolor_hollow_object_transformations(input_grid,output_grid,input_shapes))
        transformations.extend(self.find_color_frequency_transformations(input_grid,output_grid))
        transformations.extend(self.find_object_color_frequency_transformations(input_shapes,output_grid))
        transformations.extend(self.find_progressive_bar_transformations(input_grid,output_grid))
        transformations.extend(self.find_container_count_transformations(input_grid,input_shapes,output_grid,output_shapes))
        transformations.extend(self.find_bent_endpoint_path_transformations(input_grid,output_grid,input_shapes))
        transformations.extend(self.find_direct_endpoint_path_transformations(input_grid,output_grid,input_shapes))
        return transformations
    
    def get_object_reference(self, source_shape: Shape, shapes: list[Shape]) -> str | None:
        if(len(shapes) == 1):
            return "single"

        largest_shape = shapes[0]
        largest_size = largest_shape.height * largest_shape.width
        largest_count = 1

        smallest_shape = shapes[0]
        smallest_size = smallest_shape.height * smallest_shape.width
        smallest_count = 1

        for shape in shapes[1:]:
            size = shape.height * shape.width

            if(size > largest_size):
                largest_shape = shape
                largest_size = size
                largest_count = 1
            elif(size == largest_size):
                largest_count +=1

            if (size < smallest_size):
                smallest_shape = shape
                smallest_size = size
                smallest_count = 1

            elif (size == smallest_size):
                smallest_count += 1

        if(largest_count == 1 and largest_shape.object_id == source_shape.object_id):
            return "largest"
        if(smallest_count == 1 and smallest_shape.object_id == source_shape.object_id):
            return "smallest"

        return None

    def select_object_reference(self, test_shapes: list[Shape], change: dict) -> Shape | None:
        if not test_shapes:
            return None
        if (change["object_reference"] == "single"):
            if(len(test_shapes) == 1):
                return test_shapes[0]
        elif(change["object_reference"] == "largest"):
            largest_shape = test_shapes[0]
            largest_size = largest_shape.height * largest_shape.width
            largest_count = 1

            for shape in test_shapes[1:]:
                size = shape.height * shape.width

                if(size> largest_size):
                    largest_shape = shape
                    largest_size = size
                    largest_count = 1

            if (largest_count == 1):
                return largest_shape            
        return None
            

    def apply_generate_from_seed(self,input_grid: np.ndarray,test_shapes: list[Shape],change: dict) -> np.ndarray:
        output_grid = input_grid.copy()
        source_type = change.get("source_type","simple",)

        if (source_type == "object_corner"):
            source_shape = None
            source_reference = change["source_reference"]

            for shape in test_shapes:
                if (shape.color != source_reference["color"]):
                    continue


                if (shape.height != source_reference["height"]):
                    continue

                if(shape.width != source_reference["width"]):

                    continue

                if (len(shape.cells) != source_reference["cell_count"]):
                    continue

                source_shape = shape
                break

            if source_shape is None:
                return output_grid

            corner = change["corner"]
            source_color = source_shape.color

            if (corner == "top_left"):
                seed_row = source_shape.top
                seed_column = source_shape.left

            elif(corner == "top_right"):
                seed_row = source_shape.top
                seed_column = source_shape.right
            elif (corner == "bottom_left"):
                seed_row = source_shape.bottom
                seed_column = source_shape.left


            elif (corner == "bottom_right"):
                seed_row = source_shape.bottom
                seed_column = source_shape.right
            else:
                return output_grid

            delta_row, delta_column = DIRECTIONS[change["direction"]]

            current_row = seed_row + delta_row
            current_column = seed_column + delta_column

            while (0 <= current_row < output_grid.shape[0] and 0 <= current_column < output_grid.shape[1]):

                output_grid[current_row, current_column] = source_color

                current_row += delta_row
                current_column += delta_column

            return output_grid

        if (source_type == "aligned_objects"):
            return self.build_aligned_object_connections(input_grid, test_shapes,change["generated_color"])

        if (source_type == "aligned_spaced"):
            return self.build_aligned_spaced_connections(input_grid,test_shapes,change)
        
        if (source_type == "embedded"):
            non_background_colors = []

            for color in np.unique(input_grid):
                if (color != 0):
                    non_background_colors.append(int(color))

            for seed_color in non_background_colors:
                seed_cells = np.argwhere(input_grid == seed_color)

                if (len(seed_cells) != 1):
                    continue

                seed_row = int(seed_cells[0][0])
                seed_column = int(seed_cells[0][1])

                surrounding_colors = set()

                neighbors = [(seed_row - 1, seed_column),(seed_row + 1, seed_column),(seed_row, seed_column - 1),(seed_row, seed_column + 1)]

                for neighbor_row, neighbor_column in neighbors:

                    if (0 <= neighbor_row < input_grid.shape[0] and 0 <= neighbor_column < input_grid.shape[1]):
                        neighbor_color = int( input_grid[neighbor_row,neighbor_column])

                        if(neighbor_color != 0 and neighbor_color != seed_color):

                            surrounding_colors.add(neighbor_color)

                if (len(surrounding_colors) == 0):
                    continue

                direction = None

                if( seed_row == 0):
                    direction = "down"

                elif (seed_row == input_grid.shape[0] - 1):
                    direction = "up"


                elif (seed_column == 0):
                    direction = "right"

                elif( seed_column == input_grid.shape[1] - 1):
                    direction = "left"
                else:
                    up_color = input_grid[seed_row - 1,seed_column]
                    down_color = input_grid[seed_row + 1, seed_column]
                    left_color = input_grid[seed_row,seed_column - 1]
                    right_color = input_grid[seed_row,seed_column + 1]

                    if (up_color != 0 and down_color == 0):
                        direction = "up"
                    elif(down_color != 0 and up_color == 0):
                        direction = "down"

                    elif (left_color != 0 and right_color == 0):
                        direction = "left"

                    elif(right_color != 0 and left_color == 0):
                        direction = "right"

                if direction is None:
                    continue

                row_step, column_step = DIRECTIONS[direction]

                current_row = seed_row + row_step
                current_column = seed_column + column_step

                while (0 <= current_row < output_grid.shape[0] and 0 <= current_column < output_grid.shape[1]):
                    if (output_grid[current_row, current_column] == 0):
                        output_grid[current_row, current_column] = seed_color

                    current_row += row_step
                    current_column += column_step

                break

        source_shape = self.get_shape_by_reference(test_shapes,change["source_reference"])

        if (source_shape is not None and len(source_shape.cells) == 1):
            seed_row, seed_column = source_shape.cells[0]
            source_color = source_shape.color

            for extension in change["extensions"]:
                direction = extension["direction"]
                stop_type = extension["stop_type"]

                if direction not in DIRECTIONS:
                    continue

                row_step, column_step = DIRECTIONS[direction]

                current_row = seed_row + row_step
                current_column = seed_column + column_step

                if( stop_type == "grid_edge" ):
                    while (0 <= current_row < output_grid.shape[0] and 0 <= current_column < output_grid.shape[1] ):
                        output_grid[current_row, current_column] = source_color

                        current_row += row_step
                        current_column += column_step

        return output_grid


    def apply_crop_to_object(self,test_grid: np.ndarray,test_shapes: list[Shape],change: dict) -> np.ndarray:

        shape = self.select_object_reference(test_shapes,change,)

        if shape is not None:

            return test_grid[shape.top:shape.bottom + 1,shape.left:shape.right + 1].copy()


        return test_grid.copy()

    
    def apply_crop_to_region(self, input_grid: np.ndarray,test_shapes: list[Shape], change: dict ) -> np.ndarray:


        output_grid = input_grid.copy()

        marker_colors = {}

        for shape in test_shapes:

            if (len(shape.cells) != change["marker_reference"]["cell_count"]):
                continue

            if shape.color not in marker_colors:
                marker_colors[shape.color] = []

            marker_colors[shape.color].append(shape)


        for marker_color, marker_shapes in marker_colors.items():
            if(len(marker_shapes) != change["marker_reference"]["count"]):
                continue

            marker_rows = []
            marker_columns = []

            for shape in marker_shapes:
                marker_rows.append(shape.top)
                marker_columns.append(shape.left)

            unique_rows = sorted(set(marker_rows))
            unique_columns = sorted(set(marker_columns))

            if (len(unique_rows) != 2):
                continue
            if (len(unique_columns) != 2):
                continue

            top = unique_rows[0]
            bottom = unique_rows[1]
            left = unique_columns[0]
            right = unique_columns[1]

            expected_corners = {(top, left),(top, right),(bottom, left),(bottom, right)}

            actual_corners = set()

            for shape in marker_shapes:

                actual_corners.add((shape.top, shape.left) )

            if actual_corners != expected_corners:
                continue

            output_grid = input_grid[top + 1:bottom,left + 1:right].copy()

            if(change["recolor_to"] == "marker_color" ):


                for row in range(output_grid.shape[0]):
                    for column in range(output_grid.shape[1]):
                        if (output_grid[row, column] != 0):
                            output_grid[row, column] = marker_color

            break

        return output_grid

    def apply_region_combo(self, input_grid: np.ndarray,test_regions: list[dict],change: dict) -> np.ndarray:


        output_grid = input_grid.copy()

        if (len(test_regions) == 2):
            region1 = self.get_region_grid(input_grid, test_regions[0])
            region2 = self.get_region_grid(input_grid, test_regions[1])

            transformed2 = self.apply_grid_transform(region2,  change["region2_transformation"])

            filled1 = region1 != 0
            filled2 = transformed2 != 0

            if (change["operation"] == "union"):
                result = np.logical_or(filled1, filled2)
            elif (change["operation"] == "intersection"):
                result = np.logical_and(filled1, filled2)

            elif (change["operation"] == "a_minus_b"):
                result = np.logical_and( filled1,np.logical_not(filled2))

            elif (change["operation"] == "b_minus_a"):
                result = np.logical_and(filled2,np.logical_not(filled1))
            elif( change["operation"] == "xor"):
                result = np.logical_xor(filled1, filled2)

            elif (change["operation"] == "both_empty"):
                result = np.logical_and(np.logical_not(filled1),np.logical_not(filled2))

            output_grid = np.zeros(region1.shape, dtype=int)
            output_grid[result] = change["output_color"]

        return output_grid


    def apply_copy_to_empty_half(self,input_grid: np.ndarray,change: dict,) -> np.ndarray:

        output_grid = input_grid.copy()
        height = output_grid.shape[0]
        width = output_grid.shape[1]


        if (change["axis"] == "horizontal"):
            middle = height // 2

            if (change["source_side"] == "bottom"):
                source = output_grid[middle:, :].copy()
            else:
                source = output_grid[:middle, :].copy()
        else:
            middle = width // 2
            
            if (change["source_side"] == "right"):
                source = output_grid[:, middle:].copy()
            else:
                source = output_grid[:, :middle].copy()

        transformed = self.apply_grid_transform( source,change["copy_transformation"])

        if (change["axis"] == "horizontal"):
            if (change["target_side"] == "top"):
                output_grid[:middle, :] = transformed

            else:
                output_grid[middle:, :] = transformed
        else:
            if (change["target_side"] == "left"):
                output_grid[:, :middle] = transformed
            else:
                output_grid[:, middle:] = transformed

        return output_grid

    def apply_expand_object(self,input_grid: np.ndarray,test_shapes: list[Shape],change: dict) -> np.ndarray:

        output_grid = input_grid.copy()
        source_reference = change["source_reference"]
        distance = change["distance"]

        if (change.get("expand_type") == "surround"):
            matching_shapes = []


            for shape in test_shapes:
                if (source_reference.get("scope") == "all" and len(shape.cells) == source_reference["cell_count"]):
                    matching_shapes.append(shape)

            input_colors = []

            for shape in matching_shapes:
                if shape.color not in input_colors:
                    input_colors.append(shape.color)

            if (change.get("target_color_source") == "other_input_color"):

                if (len(input_colors) != 2):
                    return output_grid

                for shape in matching_shapes:
                    row, column = shape.cells[0]

                    if (shape.color == input_colors[0]):
                        target_color = input_colors[1]
                    else:
                        target_color = input_colors[0]

                    for row_step in range(-distance, distance + 1):
                        for column_step in range(-distance, distance + 1):
                            if (row_step == 0 and column_step == 0):
                                continue

                            new_row = row + row_step
                            new_column = column + column_step

                            if (0 <= new_row < output_grid.shape[0] and 0 <= new_column < output_grid.shape[1]):
                                output_grid[new_row, new_column] = target_color

                return output_grid
            
        target_color = change["target_color"]

        for shape in test_shapes:
            if (source_reference["scope"] == "all_matching" and shape.height == source_reference["height"] and shape.width == source_reference["width"]
                and len(shape.cells) == source_reference["cell_count"] and shape.color == source_reference["color"] ):

                for row, column in shape.cells:
                    for row_step in range(-distance, distance + 1):
                        for column_step in range(-distance, distance + 1):

                            new_row = row + row_step
                            new_column = column + column_step

                            if (0 <= new_row < output_grid.shape[0]and 0 <= new_column < output_grid.shape[1]):
                                output_grid[new_row, new_column] = target_color

        return output_grid

    def find_object_slots(self, input_grid: np.ndarray,target_shape: Shape ) -> list[dict]:

        slots = []

        if (target_shape.height < 2):
            return slots

        top_row = target_shape.top
        support_row = top_row + 1

        column = target_shape.left

        while (column <= target_shape.right):

            if (input_grid[top_row, column] == 0 and input_grid[support_row, column] == target_shape.color):
                start = column

                while (column <= target_shape.right and input_grid[top_row, column] == 0
                    and input_grid[support_row, column] == target_shape.color):
                    column += 1

                slots.append({"left": start,"right": column - 1,"width": column - start})

            else:
                column += 1

        return slots

    def get_shape_slot_matches(self, source_shapes: list[Shape], target_shape: Shape, slots: list[dict] ) -> list[dict]:

        sources = [
            shape
            for shape in source_shapes
            if shape.object_id != target_shape.object_id
        ]

        result = self.find_slot_assignment(
            sources,
            slots
        )

        if result is not None:
            return result
        else:
            return []

    def find_slot_assignment( self, sources: list[Shape],slots: list[dict],source_index: int = 0,matches: list[dict] | None = None) -> list[dict] | None:

        if matches is None:
            matches = []

        if (source_index == len(sources)):
            return matches

        source = sources[source_index]

        for slot in slots:
            rotation = None

            if (source.width == slot["width"]):
                rotation = "same"

            elif (source.height == slot["width"]):
                rotation = "rotation_90"

            if rotation is None:
                continue

            remaining_slots = [other for other in slots if other is not slot]

            result = self.find_slot_assignment(sources, remaining_slots,source_index + 1,
                matches + [{"source_shape": source,"slot": slot,"rotation": rotation}])

            if result is not None:
                return result

        return None

    def find_slot_move_transformations(self,input_grid: np.ndarray,output_grid: np.ndarray,input_shapes: list[Shape]) -> list[dict]:

        transformations = []

        predicted_grid = self.apply_move_to_object_slot(input_grid,input_shapes)

        if np.array_equal(predicted_grid, output_grid):

            transformations.append({ "transformation_type": "object","transformation": "move_to_object","move_type": "fit_slot"})

        return transformations

    def apply_move_to_object(self, input_grid: np.ndarray,test_shapes: list[Shape],change: dict,) -> np.ndarray:
        output_grid = input_grid.copy()

        move_type = change.get("move_type", "until")

        if move_type == "fit_slot":
            return self.apply_move_to_object_slot(input_grid,test_shapes)

        source_reference = change["source_reference"]
        target_relationship = change.get("target_relationship")
        target_reference = change.get("target_reference")
        move_type = change.get("move_type", "until")
        stop_type = change.get("stop_type")
        distance = change["distance"]

        test_object_relationships = self.get_object_to_object_relationships(test_shapes)

        for source_shape in test_shapes:

            if (len(source_shape.cells) != source_reference["cell_count"]):
                continue
            if ( "color" in source_reference and source_shape.color != source_reference["color"]):
                continue

            target_shape = None
            if target_relationship is not None:

                for relationship in test_object_relationships:

                    if (relationship["source_id"] != source_shape.object_id):
                        continue

                    if (relationship["relationship_type"] != target_relationship["relationship_type"]):
                        continue
                    if(relationship["relationship_degree"] != target_relationship["relationship_degree"]):
                        continue

                    for shape in test_shapes:
                        if (shape.object_id == relationship["target_id"]):
                            if( len(shape.cells) > len(source_shape.cells)):
                                target_shape = shape
                                break

                    if target_shape is not None:
                        break

            elif target_reference is not None:

                for shape in test_shapes:

                    if (shape.object_id == source_shape.object_id):
                        continue

                    if (shape.color != target_reference["color"]):
                        continue

                    if(len(shape.cells) != target_reference["cell_count"]):
                        continue

                    target_shape = shape
                    break

            # gotta ditch unmatched small objects here.
            if target_shape is None:
                for row, column in source_shape.cells:
                    output_grid[row, column] = 0
                continue
            if (move_type == "step"):

                source_row, source_column = source_shape.cells[0]

                row_step = 0
                column_step = 0

                if (target_shape.top > source_row):
                    row_step = 1
                elif (target_shape.top < source_row):
                    row_step = -1

                if(target_shape.left > source_column):
                    column_step = 1
                elif (target_shape.left < source_column):
                    column_step = -1

                moved_row = source_row + row_step
                moved_column = source_column + column_step

                output_grid[source_row, source_column] = 0
                output_grid[moved_row, moved_column] = source_shape.color

                continue

            source_row, source_column = source_shape.cells[0]

            moved_row = None
            moved_column = None

            if ( target_shape.left == target_shape.right and target_shape.top <= source_row <= target_shape.bottom):
                
                if (source_column < target_shape.left):
                    moved_row = source_row
                    moved_column = target_shape.left - distance
                elif (source_column > target_shape.right):
                    moved_row = source_row
                    moved_column = target_shape.right + distance

            elif (target_shape.top == target_shape.bottom and target_shape.left <= source_column <= target_shape.right):
                if (source_row < target_shape.top):
                    moved_row = target_shape.top - distance
                    moved_column = source_column

                elif(source_row > target_shape.bottom):
                    moved_row = target_shape.bottom + distance
                    moved_column = source_column

            if moved_row is None or moved_column is None:
                continue

            # remove from old spot
            output_grid[source_row, source_column] = 0

            # put in nwe spot
            output_grid[moved_row, moved_column] = source_shape.color

        return output_grid

    def apply_move_to_object_slot(self,input_grid: np.ndarray,test_shapes: list[Shape]) -> np.ndarray:

        output_grid = input_grid.copy()

        target_shape = None
        slots = []

        for shape in test_shapes:
            shape_slots = self.find_object_slots(input_grid,shape)

            if shape_slots:
                target_shape = shape
                slots = shape_slots
                break

        if target_shape is None:
            return output_grid

        matches = self.get_shape_slot_matches(test_shapes,target_shape,slots)

        if not matches:
            return output_grid

        for match in matches:

            source_shape = match["source_shape"]
            slot = match["slot"]
            rotation = match["rotation"]

            for row, column in source_shape.cells:
                output_grid[row, column] = 0

            pattern = source_shape.pattern

            if (rotation == "rotation_90"):
                pattern = self.apply_grid_transform(pattern,"rotation_90")

            target_bottom = target_shape.top
            target_top = target_bottom - pattern.shape[0] + 1
            target_left = slot["left"]

            for row in range(pattern.shape[0]):
                for column in range(pattern.shape[1]):

                    if (pattern[row, column] == 0):
                        continue

                    output_grid[target_top + row,target_left + column] = source_shape.color

        return output_grid

    def apply_recolor_hollow_object(self,input_grid: np.ndarray,test_shapes: list[Shape],change: dict) -> np.ndarray:


        output_grid = input_grid.copy()

        for shape in test_shapes:
            if (shape.color != change["source_color"]):
                continue
            if not shape.is_hollow:
                continue

            for row, column in shape.cells:
                output_grid[row, column] = change["target_color"]

        return output_grid

    def apply_recolor_hollow_region(self,input_grid: np.ndarray,test_shapes: list[Shape],change: dict) -> np.ndarray:
        all_hollow_regions = []

        for shape in test_shapes:
            hollow_regions = self.get_hollow_regions(input_grid,shape)

            for region in hollow_regions:
                all_hollow_regions.append(region)

        output_grid = input_grid.copy()

        output_grid[output_grid == 0] = change["exterior_color"]


        for region in all_hollow_regions:
            for row, column in region:
                output_grid[row, column] = change["hollow_color"]

        return output_grid

    def apply_transform_enclosed_shapes(self,input_grid: np.ndarray,test_shapes: list[Shape],change: dict ) -> np.ndarray:

            output_grid = input_grid.copy()

            transformation_source = change.get("transformation_source")
            preserve_source = change.get("preserve_source", True)

            operations = self.get_enclosed_shape_operations(test_shapes, transformation_source)

            for operation in operations:
                output_grid = self.apply_shape_transformation_at_position(output_grid,operation["shape"],
                    operation["transformation"],operation["new_top"],operation["new_left"],
                    preserve_source=preserve_source)

            return output_grid

    def apply_color_changes(self,input_grid: np.ndarray,test_shapes: list[Shape],validated_changes: list[dict],source_grid: np.ndarray | None = None) -> np.ndarray:

        if source_grid is None:
            source_grid = input_grid

        output_grid = input_grid.copy()
        original_grid = output_grid.copy()
        mapped_color = None
        mapped_source_color = None

        main_shape = None

        for change in validated_changes:
            if (change["change_type"] == "crop_to_object"):
                main_shape = self.select_object_reference(test_shapes,change)
                break

        for change in validated_changes:
            if (change["change_type"] == "color_change" and "source_color" in change and change.get("target_reference") == "mapped_color"):
                mapped_source_color = change["source_color"]
                break
        if mapped_source_color is not None:
            for color in np.unique(original_grid):
                if (color == 0):
                    continue

                if(color == mapped_source_color):
                    continue

                mapped_color = int(color)
                break


        for change in validated_changes:
            if (change["change_type"] == "color_mapping"):
                if (change.get("mapping_source") == "color_key"):

                    color_key_mappings = self.find_color_key_mappings(source_grid,test_shapes, main_shape)

                    if not color_key_mappings:
                        continue

                    color_key_mapping = color_key_mappings[0]

                    for source_color, target_color in color_key_mapping.items():
                        output_grid[original_grid == source_color] = target_color


                else:
                    output_grid[original_grid == change["from_color"]] = change["to_color"]

            elif (change["change_type"] == "color_change"):
                if ("source_color" in change and change.get("target_reference") == "mapped_color"):

                    if mapped_color is not None:
                        output_grid[original_grid == change["source_color"]] = mapped_color

                elif(change.get("source_reference") == "mapped_color"and "target_color" in change):
                    if mapped_color is not None:
                        output_grid[original_grid == mapped_color] = change["target_color"]
                else:
                    source_shape = self.get_shape_by_reference(test_shapes,change["source_reference"])
                    target_shape = self.get_shape_by_reference( test_shapes,change["target_reference"])

                    if source_shape is not None and target_shape is not None:
                        source_color = source_shape.color
                        target_color = target_shape.color

                        output_grid[original_grid == source_color] = target_color

            elif (change["change_type"] == "make_hollow"):
                if (change["source_reference"] == "all_objects"):

                    for shape in test_shapes:
                        top = shape.top
                        bottom = shape.bottom
                        left = shape.left
                        right = shape.right
                        color = shape.color

                        for row in range(top, bottom + 1):
                            for column in range(left, right + 1):

                                if (original_grid[row, column] != color):
                                    continue

                                if(row != top and row != bottom and column != left and column != right):
                                    output_grid[row, column] = change["fill_color"]

        return output_grid

    def apply_validated_changes(self, test_grid: np.ndarray, test_shapes: list[Shape], validated_changes: list[dict])-> np.ndarray:
        output_grid = test_grid.copy()
        test_relationships = self.get_object_grid_relationships(test_grid, test_shapes)
        test_regions = self.get_grid_regions(test_grid, "test_grid", test_shapes, test_relationships)

        for change in validated_changes:
                if(change["change_type"] == "crop_to_object"):
                    output_grid = self.apply_crop_to_object(output_grid, test_shapes,change)

                elif (change["change_type"] == "crop_to_region"):
                    output_grid = self.apply_crop_to_region(output_grid,test_shapes,change)
                elif(change["change_type"] == "rotation_90"):

                    output_grid = self.apply_grid_transform(output_grid,"rotation_90")

                elif (change["change_type"] == "rotation_180"):
                    output_grid = self.apply_grid_transform( output_grid,"rotation_180")

                elif (change["change_type"] == "rotation_270"):
                    output_grid = self.apply_grid_transform(output_grid,"rotation_270")

                elif (change["change_type"] == "flipped_h"):
                    output_grid = self.apply_grid_transform(output_grid,"flipped_h")

                elif (change["change_type"] == "flipped_v"):
                    output_grid = self.apply_grid_transform( output_grid,"flipped_v")

                elif (change["change_type"] == "panel_combo"):
                    if np.array_equal(output_grid, test_grid):
                        panel_regions = test_regions
                        panel_relationships = test_relationships
                    else:
                        panel_shapes = self.identify_shapes(output_grid, "test_grid")
                        panel_relationships = self.get_object_grid_relationships(output_grid,panel_shapes )
                        panel_regions = self.get_grid_regions(output_grid,"test_grid",panel_shapes, panel_relationships)

                    combined_panels_grid = self.apply_validated_panel_combo(output_grid, panel_regions, panel_relationships,change)

                    if combined_panels_grid is not None:
                        output_grid = combined_panels_grid

                elif (change["change_type"] == "tile_transformation"):
                    output_grid = self.apply_tile_transformations( output_grid, change["tile_transformations"])

                elif(change["change_type"] == "flipped_h_rotation_90"):
                    output_grid = np.rot90(np.fliplr(output_grid), 1).copy()

                elif (change["change_type"] == "flipped_h_rotation_270"):
                    output_grid = np.rot90(np.fliplr(output_grid), 3).copy()

                elif (change["change_type"] == "region_combo"):
                    output_grid = self.apply_region_combo(output_grid,test_regions,change)

                elif change["change_type"] == "complete_sig_region_combos":
                    output_grid = self.apply_sig_region_groups(output_grid,test_regions)

                elif (change["change_type"] == "copy_to_empty_half"):
                    output_grid = self.apply_copy_to_empty_half(output_grid,change)

                elif (change["change_type"] == "color_frequency"):
                    color_order = self.get_color_frequency_order(output_grid)
                    output_grid = self.build_color_frequency_grid(color_order,change["start"],change["direction"])
                elif change["change_type"] == "object_color_frequency":
                    object_color_order = self.get_object_color_frequency_order(test_shapes,change["exclude_source"])
                    output_grid = self.build_color_frequency_grid(object_color_order, change["start"],change["direction"])
                elif (change["change_type"] == "container_referenced_count"):
                    output_grid = self.apply_container_referenced_count(output_grid, test_shapes,change)
                elif (change["change_type"] == "progressive_bar"):
                    bar_info = self.get_single_bar_info(output_grid)
                    if bar_info is not None:
                        sequence_count = (bar_info["grid_length"]// change["divisor"])
                        output_grid = self.build_progressive_bar_grid(bar_info,sequence_count,change["sequence_start"],change["length_change"])
                elif (change["change_type"] == "bent_endpoint_path"):
                    output_grid = self.apply_bent_endpoint_path(output_grid,test_shapes,change)
                elif(change["change_type"] == "direct_endpoint_path"):
                    output_grid = self.apply_direct_endpoint_path(output_grid,test_shapes,change)
                
                elif (change["change_type"] == "generate_from_seed"):
                    output_grid = self.apply_generate_from_seed(output_grid,test_shapes,change)

                elif (change["change_type"] == "expand_object"):
                    output_grid = self.apply_expand_object(output_grid,test_shapes, change)

                elif (change["change_type"] == "move_to_object"):
                    output_grid = self.apply_move_to_object(output_grid,test_shapes,change)

                elif (change["change_type"] == "transform_enclosed_shapes"):
                    output_grid = self.apply_transform_enclosed_shapes(output_grid, test_shapes,change)
                
                elif (change["change_type"] == "recolor_hollow_object"):
                    output_grid = self.apply_recolor_hollow_object( output_grid,test_shapes,change)

                elif (change["change_type"] == "recolor_hollow_region"):
                    output_grid = self.apply_recolor_hollow_region(output_grid,test_shapes,change)
                
        output_grid = self.apply_color_changes(output_grid,test_shapes,validated_changes,test_grid)

        return output_grid

 
    def changes_match(self, change: dict,other: dict,color_change_keys: list[str]) -> bool:
        if(change["change_type"] != other["change_type"]):
            return False

        if (change.get("exact_solution") == True and other.get("exact_solution") == True):
            return True
        elif (change["change_type"] == "tile_transformation"):
            return change.get("tile_transformations") == other.get("tile_transformations")
        
        elif(change["change_type"] == "panel_combo"):

            return (change.get("orientation") == other.get("orientation")and change.get("panel_count") == other.get("panel_count"))
        
        elif (change["change_type"] == "copy_to_empty_half"):
            if (change["axis"] == other["axis"]and change["source_side"] == other["source_side"]
                and change["target_side"] == other["target_side"]
                and change["copy_transformation"] == other["copy_transformation"]):
                return True

        elif (change["change_type"] == "color_frequency"):
            return (change["start"] == other["start"] and change["direction"] == other["direction"])

        elif change["change_type"] == "object_color_frequency":
            return (change["exclude_source"] == other["exclude_source"] and change["start"] == other["start"] and change["direction"] == other["direction"])

        elif change["change_type"] == "container_referenced_count":
            return (change["reference"] == other["reference"] and change["output_height"] == other["output_height"] and change["output_width"] == other["output_width"]
                and change["start"] == other["start"]  and change["direction"] == other["direction"])

        elif (change["change_type"] == "progressive_bar"):
            return (change["orientation"] == other["orientation"] and change["anchor"] == other["anchor"] and change["sequence_start"] == other["sequence_start"] 
                    and change["length_change"] == other["length_change"] and change["divisor"] == other["divisor"])

        elif change["change_type"] == "bent_endpoint_path":
            return (change["anchor_color"] == other["anchor_color"] and change["target_color"] == other["target_color"]
                and change["path_color"] == other["path_color"] and change["diagonal_steps"] == other["diagonal_steps"])

        elif change["change_type"] == "direct_endpoint_path":
            return (change["endpoint_color"] == other["endpoint_color"] and change["crossing_color"] == other["crossing_color"])
        
        elif (change["change_type"] == "complete_sig_region_combos"):
            return True

        elif (change["change_type"] == "transform_enclosed_shapes"):
            return (change.get("transformation_source") == other.get("transformation_source")
                    and change.get("preserve_source") == other.get("preserve_source"))    
            
        elif (change["change_type"] == "recolor_hollow_region"):

            if (change["hollow_color"] == other["hollow_color"] and change["exterior_color"] == other["exterior_color"]):
                return True
            
        elif(change["change_type"] == "recolor_hollow_object"):

            if (change["source_color"] != other["source_color"] or (change["target_color"] != other["target_color"])):
                return False

            return True
        
        elif change["change_type"] == "color_mapping":
            if (change.get("mapping_source") == "color_key"
                and other.get("mapping_source") == "color_key"):
                return True

            if ( change.get("from_color") != other.get("from_color")
                or change.get("to_color") != other.get("to_color")):
                return False

            return True
        
        elif(change["change_type"] == "color_change"):
            change_values = {}
            other_values = {}

            for key in color_change_keys:
                if key in change:
                    change_values[key] = change[key]

                if key in other:
                    other_values[key] = other[key]

            if change_values == other_values:
                return True
            
        elif (change["change_type"] == "make_hollow"):
            if (change["source_reference"] == other["source_reference"]and change["fill_color"] == other["fill_color"]):
                return True
        elif (change["change_type"] == "fill_in"):
            if change["source_reference"] == other["source_reference"]:
                return True
            
        elif(change["change_type"] == "crop_to_object"):
            if(change["object_reference"] == other["object_reference"]):

                return True
        elif( change["change_type"] == "region_combo"):
            if (change["region2_transformation"] == other["region2_transformation"] and change["operation"] == other["operation"]
                and change["output_color"] == other["output_color"]):

                return True
        elif (change["change_type"] == "generate_from_seed"):

            if (change["source_reference"] != other["source_reference"] or change.get("source_type", "simple") != other.get("source_type", "simple")
                or change.get("extensions") != other.get("extensions") or change.get("stop_type") != other.get("stop_type")):

                return False
            
            if (change.get("source_type") == "object_corner"):
                if(change.get("corner") != other.get("corner") or change.get("direction") != other.get("direction")):
                    return False

            if (change.get("source_type") == "aligned_objects"):
                if (change.get("generated_color") != other.get("generated_color")):
                    return False
                if change.get("spacing") != other.get("spacing"):
                    return False

                if change.get("start_offset") != other.get("start_offset"):
                    return False

                if change.get("line_type") != other.get("line_type"):
                    return False
            return True
        
        elif change["change_type"] == "expand_object":
            if (change["source_reference"] != other["source_reference"]):
                return False
            if (change["distance"] != other["distance"]):
                return False
            if( change.get("expand_type") != other.get("expand_type")):
                return False
            if (change.get("target_color") != other.get("target_color")):
                return False
            if (change.get("target_color_source") != other.get("target_color_source")):
                return False

            return True
        
        elif change["change_type"] == "move_to_object":
            move_type = change.get("move_type", "until")
            other_move_type = other.get("move_type", "until")

            if (move_type != other_move_type):
                return False

            if (move_type == "fit_slot"):
                return True
            
            if (change["source_reference"] == other["source_reference"] and change.get("target_relationship") == other.get("target_relationship")
                and change.get("target_reference") == other.get("target_reference") and change.get("move_type", "until") == other.get("move_type", "until")
                and change.get("stop_type") == other.get("stop_type") and change["distance"] == other["distance"]):
                return True
            
        elif change["change_type"] == "crop_to_region":

            if (
                change["marker_reference"] == other["marker_reference"]
                and change["crop_area"] == other["crop_area"]
                and change["recolor_to"] == other["recolor_to"]
            ):
                return True

        return False


    def filter_redundant_changes(self,validated_changes: list[dict],) -> list[dict]:
        specific_color_changes = []

        for change in validated_changes:

            if (change["change_type"] == "recolor_hollow_object"):
                specific_color_changes.append((change["source_color"],change["target_color"]))

        filtered_changes = []

        for change in validated_changes:

            if (change["change_type"] == "color_mapping"):

                if (change.get("mapping_source") == "color_key"):
                    filtered_changes.append(change)
                    continue

                color_pair = (change["from_color"],change["to_color"])

                if color_pair in specific_color_changes:
                    continue

            filtered_changes.append(change)

        validated_changes = filtered_changes

        has_panel_combo = any(
            change["change_type"] == "panel_combo"
            for change in validated_changes)

        if has_panel_combo:
            validated_changes = [change
                for change in validated_changes
                if change["change_type"] != "region_combo"]

        return validated_changes



    def build_validated_change( self,change: dict,color_change_keys: list[str]) -> dict:

        if change.get("exact_solution"):

            return {"change_type": change["change_type"], 
                    "exact_solution": True}
        
        elif (change["change_type"] == "panel_combo"):
            return {
                "change_type": "panel_combo",
                "orientation": change["orientation"],
                "panel_count": change["panel_count"],
                "valid_candidates": change["valid_candidates"],
            }

        elif (change["change_type"] == "complete_sig_region_combos"):
            return {"change_type": "complete_sig_region_combos"}
        
        elif( change["change_type"] == "tile_transformation"):
            return {
                "change_type": "tile_transformation",
                "tile_transformations": change["tile_transformations"]}
        
        elif ( change["change_type"] == "copy_to_empty_half" ):
            return {
                "change_type": "copy_to_empty_half",
                "axis": change["axis"],
                "source_side": change["source_side"],
                "target_side": change["target_side"],
                "copy_transformation": change["copy_transformation"]}
        elif (change["change_type"] == "color_frequency"):
            return {
                "change_type": "color_frequency",
                "start": change["start"],
                "direction": change["direction"]}
        elif change["change_type"] == "object_color_frequency":
            return {
                "change_type": "object_color_frequency",
                "exclude_source": change["exclude_source"],
                "start": change["start"],
                "direction": change["direction"]}
        elif (change["change_type"] == "container_referenced_count"):
            return {
                "change_type": "container_referenced_count",
                "reference": change["reference"],
                "output_height": change["output_height"],
                "output_width": change["output_width"],
                "start": change["start"],
                "direction": change["direction"]}
        elif (change["change_type"] == "progressive_bar"):
            return {
                "change_type": "progressive_bar",
                "orientation": change["orientation"],
                "anchor": change["anchor"],
                "sequence_start": change["sequence_start"],
                "length_change": change["length_change"],
                "divisor": change["divisor"]}
        elif (change["change_type"] == "bent_endpoint_path"):
            return {
                "change_type": "bent_endpoint_path",
                "anchor_color": change["anchor_color"],
                "target_color": change["target_color"],
                "path_color": change["path_color"],
                "diagonal_steps": change["diagonal_steps"] }
        elif change["change_type"] == "direct_endpoint_path":
            return {
                "change_type": "direct_endpoint_path",
                "endpoint_color": change["endpoint_color"],
                "crossing_color": change["crossing_color"]}
        
        elif (change["change_type"] == "recolor_hollow_region"):

            return {
                "change_type": "recolor_hollow_region",
                "hollow_color": change["hollow_color"],
                "exterior_color": change["exterior_color"]}

        elif (change["change_type"] == "recolor_hollow_object" ):

            return {
                "change_type": "recolor_hollow_object",
                "source_color": change["source_color"],
                "target_color": change["target_color"]}
       
        elif change["change_type"] == "color_mapping":

            if change.get("mapping_source") == "color_key":
                return {
                    "change_type": "color_mapping",
                    "mapping_source": "color_key"}

            return {
                "change_type": "color_mapping",
                "from_color": change["from_color"],
                "to_color": change["to_color"]}


        
        elif (change["change_type"] == "color_change"):
            validated_change = {"change_type": "color_change" }
            for key in color_change_keys:
                if key in change:
                    validated_change[key] = change[key]
            return validated_change
        
        elif (change["change_type"] == "make_hollow"):
            return {
                "change_type": "make_hollow",
                "source_reference": change["source_reference"],
                "fill_color": change["fill_color"] }
        
        elif (change["change_type"] == "fill_in"):
            return {
                "change_type": "fill_in",
                "source_reference": change["source_reference"]}

        
        elif(change["change_type"] == "crop_to_object"):
            return {
                "change_type": "crop_to_object",
                "object_reference": change["object_reference"]}
        
        elif(change["change_type"] == "region_combo" ):
            return {
                "change_type": "region_combo",
                "region2_transformation": change["region2_transformation"],
                "operation": change["operation"],
                "output_color": change["output_color"] }

        
        elif (change["change_type"] == "generate_from_seed") :

            validated_change = {"change_type": "generate_from_seed",
                "source_reference": change["source_reference"],
                "source_type": change.get(
                    "source_type",
                    "simple",
                )}

            if "extensions" in change:
                validated_change["extensions"] = change["extensions"]

            if "stop_type" in change:
                validated_change["stop_type"] = change["stop_type"]

            if "corner" in change:
                validated_change["corner"] = change["corner"]

            if "direction" in change:
                validated_change["direction"] = change["direction"]

            if "generated_color" in change:
                validated_change["generated_color"] = change["generated_color"]

            if "spacing" in change:
                validated_change["spacing"] = change["spacing"]

            if "start_offset" in change:
                validated_change["start_offset"] = change["start_offset"]

            if "line_type" in change:
                validated_change["line_type"] = change["line_type"]

            return validated_change

        
        elif (change["change_type"] == "expand_object"):
            validated_change = {
                "change_type": "expand_object",
                "source_reference": change["source_reference"],
                "distance": change["distance"]
            }

            if "expand_type" in change:
                validated_change["expand_type"] = change["expand_type"]
            if "target_color" in change:
                validated_change["target_color"] = change["target_color"]
            if "target_color_source" in change:
                validated_change["target_color_source"] = change["target_color_source"]

            return validated_change

        
        elif (change["change_type"] == "move_to_object"):

            move_type = change.get("move_type", "until")

            if (move_type == "fit_slot"):
                return {
                    "change_type": "move_to_object",
                    "move_type": "fit_slot"
                }

            validated_change = {
                 "change_type": "move_to_object",
                "source_reference": change["source_reference"],
                "move_type": change.get("move_type", "until"),
                "distance": change["distance"]}

            if "target_relationship" in change:
                validated_change["target_relationship"] = change["target_relationship"]

            if "target_reference" in change:
                validated_change["target_reference"] = change["target_reference"]

            if "stop_type" in change:
                validated_change["stop_type"] = change["stop_type"]


            return validated_change
        
        elif(change["change_type"] == "crop_to_region"):

            return {
                "change_type": "crop_to_region",
                "marker_reference": change["marker_reference"],
                "crop_area": change["crop_area"],
                "recolor_to": change["recolor_to"] }

        elif (change["change_type"] == "transform_enclosed_shapes"):
            return {
                "change_type": "transform_enclosed_shapes",
                "transformation_source": change["transformation_source"],
                "preserve_source": change["preserve_source"]
            }
        
        return {}


    def get_common_tile_transformations(self, tile_candidates: list[dict]) -> list[list[str]] | None:

        if not tile_candidates:
            return None

        first_variants = tile_candidates[0].get("tile_transformation_variants")

        if not first_variants:
            return None

        common_transforms = []

        for row in range(len(first_variants)):
            common_row = []

            for column in range(len(first_variants[row])):
                common = set(first_variants[row][column])

                for candidate in tile_candidates[1:]:

                    variants = candidate.get( "tile_transformation_variants")

                    if variants is None:
                        return None
                    if (row >= len(variants)):
                        return None
                    if (column >= len(variants[row])):
                        return None

                    common = common.intersection(variants[row][column])

                    if not common:
                        return None

                transform_order = ["same","flipped_h", "flipped_v","rotation_90",
                    "rotation_180", "rotation_270"]

                selected_transform = None

                for transform_name in transform_order:
                    if transform_name in common:
                        selected_transform = transform_name
                        break



                if selected_transform is None:
                    return None

                common_row.append(selected_transform)

            common_transforms.append(common_row)

        return common_transforms


    def validate_change_candidates(self, change_candidates: list[list[dict]]) -> list[dict]:
        validated_changes = []
        color_change_keys = ["source_reference", "target_reference","source_color","target_color"]
        if not change_candidates:
            return validated_changes

        tile_candidates = []

        for candidates in change_candidates:
            tile_candidate = None

            for candidate in candidates:
                if (candidate.get("change_type") == "tile_transformation"):
                    tile_candidate = candidate
                    break

            if tile_candidate is None:
                tile_candidates = []
                break

            tile_candidates.append(tile_candidate)

        if (tile_candidates):
            common_tile_transformations = self.get_common_tile_transformations(tile_candidates)

            if common_tile_transformations is not None:
                validated_changes.append({
                    "change_type": "tile_transformation",
                    "tile_transformations": common_tile_transformations})

        first_training_changes = change_candidates[0]

        for change in first_training_changes:
            if change["change_type"] == "tile_transformation":
                continue

            found_in_all = True

            for candidates in change_candidates[1:]:
                found = False

                for other in candidates:

                    if self.changes_match(change,other, color_change_keys ):
                        found = True
                        break

                if not found:
                    found_in_all = False
                    break

            if found_in_all and (change["change_type"] == "panel_combo"):
                shared_candidates = self.get_shared_panel_candidates( change, change_candidates[1:], color_change_keys)

                if not shared_candidates:
                    continue

                change = dict(change)
                change["valid_candidates"] = shared_candidates

            if found_in_all:
                validated_change = self.build_validated_change( change, color_change_keys)

                if validated_change:
                    validated_changes.append( validated_change
                                             )
        return self.filter_redundant_changes(
            validated_changes
        )


        


    def get_other_grid_change_candidates( self,grid_transformations: list[dict],training_set: int ) -> list[dict]:


        candidates = []

        for transformation in grid_transformations:
            if (transformation["transformation"] == "crop_to_object"):
                candidates.append({
                    "change_type": "crop_to_object",
                    "source_id": transformation["source_id"],
                    "object_reference": transformation["object_reference"],
                    "training_set": training_set
                })
            elif (transformation["transformation"] == "crop_to_region"):

                candidates.append({
                    "change_type": "crop_to_region",
                    "marker_reference": transformation["marker_reference"],
                    "crop_area": transformation["crop_area"],
                    "recolor_to": transformation["recolor_to"],
                    "training_set": training_set
                })
            elif(transformation["transformation"] == "recolor_hollow_region"):
                candidates.append({
                    "change_type": "recolor_hollow_region",
                    "hollow_color": transformation["hollow_color"],
                    "exterior_color": transformation["exterior_color"],
                    "training_set": training_set
                })
            elif (transformation["transformation"] == "recolor_hollow_object"):
                candidates.append({
                    "change_type": "recolor_hollow_object",
                    "source_color": transformation["source_color"],
                    "target_color": transformation["target_color"],
                    "training_set": training_set
                })
            elif (transformation["transformation"] == "color_frequency"):
                candidates.append({
                    "change_type": "color_frequency",
                    "start": transformation["start"],
                    "direction": transformation["direction"],
                    "training_set": training_set
                })
            elif (transformation["transformation"] == "object_color_frequency"):
                candidates.append({
                    "change_type": "object_color_frequency",
                    "exclude_source": transformation["exclude_source"],
                    "start": transformation["start"],
                    "direction": transformation["direction"],
                    "training_set": training_set
                })
            elif (transformation["transformation"] == "container_referenced_count"):
                candidates.append({
                    "change_type": "container_referenced_count",
                    "reference": transformation["reference"],
                    "output_height": transformation["output_height"],
                    "output_width": transformation["output_width"],
                    "start": transformation["start"],
                    "direction": transformation["direction"],
                    "training_set": training_set
                })
            elif (transformation["transformation"] == "progressive_bar"):
                candidates.append({
                    "change_type": "progressive_bar",
                    "orientation": transformation["orientation"],
                    "anchor": transformation["anchor"],
                    "sequence_start": transformation["sequence_start"],
                    "length_change": transformation["length_change"],
                    "divisor": transformation["divisor"],
                    "training_set": training_set
                })
            elif transformation["transformation"] == "bent_endpoint_path":
                candidates.append({
                    "change_type": "bent_endpoint_path",
                    "anchor_color": transformation["anchor_color"],
                    "target_color": transformation["target_color"],
                    "path_color": transformation["path_color"],
                    "diagonal_steps": transformation["diagonal_steps"],
                    "training_set": training_set
                })
            elif transformation["transformation"] == "direct_endpoint_path":
                candidates.append({
                    "change_type": "direct_endpoint_path",
                    "endpoint_color": transformation["endpoint_color"],
                    "crossing_color": transformation["crossing_color"],
                    "training_set": training_set
                })

        return candidates

    def get_grid_change_candidates( self,grid_transformations: list[dict],training_set: int) -> list[dict]:
        
        change_candidates = []
        exact_grid_changes = [
            "rotation_90",
            "rotation_180",
            "rotation_270",
            "flipped_h",
            "flipped_v",
            "flipped_h_rotation_90",
            "flipped_h_rotation_270",
        ]

        for exact_grid_change in exact_grid_changes:
            for transformation in grid_transformations:
                if (transformation["transformation"] == exact_grid_change):
                    change_candidates.append({
                        "change_type": transformation["transformation"],
                        "exact_solution": True,
                        "training_set": training_set})
                    # return change_candidates

        for transformation in grid_transformations:
            if (transformation["transformation"] == "copy_to_empty_half" ):
                change_candidates.append({
                    "change_type": "copy_to_empty_half",
                    "axis": transformation["axis"],
                    "source_side": transformation["source_side"],
                    "target_side": transformation["target_side"],
                    "copy_transformation": transformation["copy_transformation"],
                    "training_set": training_set
                })

        change_candidates.extend(self.get_other_grid_change_candidates(grid_transformations,training_set))

        return change_candidates

    def get_region_change_candidates(self,region_combo_transformations: list[dict],training_set: int) -> list[dict]:
        
        change_candidates = []
        region_transform_changes = [
            "same",
            "flipped_h",
            "flipped_v",
            "rotation_90",
            "rotation_180",
            "rotation_270",
        ]

        region_candidate_found = False

        for preferred_change in region_transform_changes:
            for transformation in region_combo_transformations:
                if (transformation["region2_transformation"] != preferred_change):
                    continue

                change_candidates.append({
                    "change_type": "region_combo",
                    "region2_transformation": transformation["region2_transformation"],
                    "operation": transformation["operation"],
                    "output_color": transformation["output_color"],
                    "training_set": training_set})

                region_candidate_found = True
                break

            if region_candidate_found:
                break

        return change_candidates



    def build_color_mapping_candidates(self,input_output_transformations: list[dict], training_set: int) -> list[dict]:
        
        change_candidates = []
        color_changes = {}

        for transformation in input_output_transformations:
            if (transformation["transformation"] != "color_change"):
                continue

            color_change = (transformation["from_color"], transformation['to_color'])

            if color_change not in color_changes:
                color_changes[color_change] = 0

            color_changes[color_change] +=1

        for color_change, count in color_changes.items():
            change_candidates.append({"change_type": "color_mapping",
                "from_color": color_change[0],
                "to_color": color_change[1],
                "count_objects": count,
                "training_set": training_set})

        return change_candidates



    def get_object_change_candidates(self,input_output_transformations: list[dict], training_set: int ) -> list[dict]:
        change_candidates = []

        make_hollow_count = 0
        fill_in_count = 0
        move_to_object_found = False

        for transformation in input_output_transformations:
            if (transformation["transformation"] == "make_hollow"):
                make_hollow_count += 1
                continue
            elif (transformation["transformation"] == "fill_in"):
                fill_in_count += 1
                continue

            elif (transformation["transformation"] == "generate_from_seed"):

                change_candidate = {
                    "change_type": "generate_from_seed",
                    "source_reference": transformation["source_reference"],
                    "source_type": transformation.get( "source_type", "simple"),
                    "training_set": training_set
                }

                if "extensions" in transformation:
                    change_candidate["extensions"] = transformation["extensions"]

                if "direction" in transformation:
                    change_candidate["direction"] = transformation["direction"]

                if "corner" in transformation:
                    change_candidate["corner"] = transformation["corner"]

                if "stop_type" in transformation:
                    change_candidate["stop_type"] = transformation["stop_type"]

                if "generated_color" in transformation:
                    change_candidate["generated_color"] = transformation["generated_color"]

                if "spacing" in transformation:
                    change_candidate["spacing"] = transformation["spacing"]

                if "start_offset" in transformation:
                    change_candidate["start_offset"] = transformation["start_offset"]

                if "line_type" in transformation:
                    change_candidate["line_type"] = transformation["line_type"]

                change_candidates.append(change_candidate)

            elif (transformation["transformation"] == "expand_object" ):
                change_candidate = {
                    "change_type": "expand_object",
                    "source_reference": transformation["source_reference"],
                    "distance": transformation["distance"],
                    "training_set": training_set}
                
                if "expand_type" in transformation:
                    change_candidate["expand_type"] = transformation["expand_type"]

                if "target_color" in transformation:
                    change_candidate["target_color"] = transformation["target_color"]

                if "target_color_source" in transformation:
                    change_candidate["target_color_source"] = transformation["target_color_source"]

                change_candidates.append(change_candidate)

                continue

            elif (transformation["transformation"] == "move_to_object"):

                if move_to_object_found:
                    continue

                if (transformation.get("move_type") == "fit_slot"):
                    change_candidates.append({
                        "change_type": "move_to_object",
                        "move_type": "fit_slot",
                        "training_set": training_set
                    })

                    move_to_object_found = True
                    continue

                change_candidate = {
                    "change_type": "move_to_object",
                    "source_reference": transformation["source_reference"],
                    "move_type": transformation.get("move_type", "until"),
                    "distance": transformation["distance"],
                    "training_set": training_set}

                if "target_relationship" in transformation:
                    change_candidate["target_relationship"] = transformation["target_relationship"]

                if "target_reference" in transformation:
                    change_candidate["target_reference"] = transformation["target_reference"]

                if "stop_type" in transformation:
                    change_candidate["stop_type"] = transformation["stop_type"]

                change_candidates.append(change_candidate)

                move_to_object_found = True
                continue
            elif (transformation["transformation"] == "transform_enclosed_shapes"):
                change_candidates.append({
                    "change_type": "transform_enclosed_shapes",
                    "transformation_source":transformation["transformation_source"],
                    "preserve_source": transformation["preserve_source"],
                    "training_set": training_set})

                continue

            
            if(transformation["transformation"] != "color_change"):
                continue

            if (transformation["source_reference"] is not None
                and transformation["target_reference"] is not None):
                change_candidates.append({
                    "change_type": "color_change",
                    "source_reference": transformation["source_reference"],
                    "target_reference": transformation["target_reference"],
                    "training_set": training_set})


        change_candidates.extend(self.build_color_mapping_candidates(input_output_transformations,training_set) )

        if (len(input_output_transformations) > 0 ):
            if(make_hollow_count == len(input_output_transformations)):

                change_candidates.append({
                    "change_type": "make_hollow",
                    "source_reference": "all_objects",
                    "fill_color": 0,
                    "training_set": training_set}
                    ) 
                
            elif(fill_in_count == len(input_output_transformations)):
                change_candidates.append({
                    "change_type": "fill_in",
                    "source_reference": "all_objects",
                    "training_set": training_set})
            
        return change_candidates


    def get_color_change_candidates(  self, color_mappings: list[dict],training_set: int) -> list[dict]:
        
        change_candidates = []

        for start_mapping in color_mappings:
            for next_mapping in color_mappings:
                if start_mapping == next_mapping:
                    continue

                if(start_mapping["to_color"] == next_mapping["from_color"] and next_mapping["to_color"] == 0):
                    change_candidates.append({
                        "change_type": "color_change",
                        "source_color": start_mapping["from_color"],
                        "target_reference": "mapped_color",
                        "training_set": training_set})

                    change_candidates.append({
                        "change_type": "color_change",
                        "source_reference": "mapped_color",
                        "target_color": 0,
                        "training_set": training_set})

        return change_candidates

    def get_change_candidates(self,analysis: ProblemAnalysis,training_set: int) -> list[dict]:
        change_candidates = []

        grid_candidates = self.get_grid_change_candidates(analysis.grid_transformations,training_set)

        filtered_grid_candidates = []

        for candidate in grid_candidates:

            if (candidate.get("change_type") == "crop_to_object"):

                source_shape = None

                for shape in analysis.input_shapes:
                    if (shape.object_id == candidate.get("source_id")):
                        source_shape = shape
                        break

                if (source_shape is not None and source_shape.top == 0 and source_shape.left == 0
                    and source_shape.bottom == analysis.input_grid.shape[0] - 1 and source_shape.right == analysis.input_grid.shape[1] - 1):
                    continue

            filtered_grid_candidates.append(candidate)

        grid_candidates = filtered_grid_candidates

        if any(candidate.get("exact_solution") for candidate in grid_candidates):
            return grid_candidates
        
        change_candidates.extend(grid_candidates)

        tile_change = self.find_tile_transformations(analysis.input_grid, analysis.output_grid)

        if tile_change is not None:
            tile_change["training_set"] = training_set
            change_candidates.append(tile_change)

        panel_combo_change = self.find_panel_combo_transformations(analysis.input_grid,analysis.output_grid,analysis.input_regions,analysis.input_relationships)

        if panel_combo_change is not None:
            panel_combo_change["training_set"] = training_set
            change_candidates.append(panel_combo_change)

        predicted = self.apply_sig_region_groups(analysis.input_grid,analysis.input_regions)

        if np.array_equal(predicted, analysis.output_grid):
            change_candidates.append({
                "change_type": "complete_sig_region_combos",
                "training_set": training_set
            })

        region_candidates = self.get_region_change_candidates(analysis.region_combo_transformations,training_set)
        change_candidates.extend(region_candidates)

        object_candidates = self.get_object_change_candidates(analysis.input_output_transformations,training_set)

        secondary_object_candidates = []
        for candidate in object_candidates:
            if candidate["change_type"] in ("make_hollow", "fill_in"):
                secondary_object_candidates.append(candidate)
            else:
                change_candidates.append(candidate)

        color_candidates = self.get_color_change_candidates(analysis.color_mappings, training_set )
        # color_key_mappings = self.find_color_key_mappings(analysis.input_shapes)

        # if color_key_mappings:
            # for mapping in color_key_mappings:

        for candidate in grid_candidates:

            if candidate.get("change_type") != "crop_to_object":
                continue

            source_shape = self.get_shape_by_reference(analysis.input_shapes,candidate["object_reference"])

            if source_shape is None:
                continue

            color_key_mappings = self.find_color_key_mappings(analysis.input_grid,analysis.input_shapes,source_shape)

            for mapping in color_key_mappings:
                cropped_grid = analysis.input_grid[
                    source_shape.top:source_shape.bottom + 1,
                    source_shape.left:source_shape.right + 1].copy()

                original_crop = cropped_grid.copy()

                for source_color, target_color in mapping.items():
                    cropped_grid[original_crop == source_color] = target_color

                if np.array_equal(cropped_grid,analysis.output_grid):
                    change_candidates.append({
                        "change_type": "color_mapping",
                        "mapping_source": "color_key",
                        "training_set": training_set
                    })

                    break
            
        change_candidates.extend(color_candidates)

        change_candidates.extend(secondary_object_candidates)
        return change_candidates
    

    
    def find_basic_object_transformations( self,pair: tuple,source_shape: Shape,target_shape: Shape,same_color: bool,different_color: bool,
        same_shape: bool,input_shapes: list[Shape],input_grid: np.ndarray,output_grid: np.ndarray) -> list[dict]:

        transformations = []
        source_cells = set(source_shape.cells)
        target_cells = set(target_shape.cells)

        if(same_color and source_shape.is_hollow != target_shape.is_hollow):
            transformation = None
            if(source_shape.is_hollow == False and target_cells.issubset(source_cells)):
                transformation = "make_hollow"
            if(source_shape.is_hollow == True and source_cells.issubset(target_cells)):
                transformation = "fill_in"
            if transformation is not None:
                transformations.append({
                    "transformation_type": "object",
                    "transformation": transformation,
                    "source_reference": self.get_object_reference(source_shape,input_shapes),
                    "source_id": pair[0],
                    "target_id": pair[1],
                })

        same_grid_size = input_grid.shape == output_grid.shape

        if (same_color and same_shape and (not same_grid_size or (
                    source_shape.top == target_shape.top and source_shape.left == target_shape.left))):
            
            transformations.append({
                "transformation_type": "object",
                "transformation": "none",
                "source_id": pair[0],
                "target_id": pair[1]
            })
        elif (same_shape and different_color and ( not same_grid_size or (
                    source_shape.top == target_shape.top and source_shape.left == target_shape.left ) )):
            source_reference = self.get_object_reference(source_shape,input_shapes)
            target_reference = None

            for input_shape in input_shapes:
                if(input_shape.color != target_shape.color):
                    continue

                target_reference = self.get_object_reference(input_shape, input_shapes)
                if target_reference is not None:
                    break

            transformations.append({
                "transformation_type": "object",
                "transformation": "color_change",
                "source_reference": source_reference,
                "target_reference": target_reference,
                "from_color": source_shape.color,
                "to_color": target_shape.color,
                "source_id": pair[0],
                "target_id": pair[1]
            })

        return transformations


    def find_simple_seed_transformations(self,pair: tuple,source_shape: Shape,target_shape: Shape,same_color: bool,input_shapes: list[Shape],output_grid: np.ndarray) -> list[dict]:
        
        transformations = []
        target_cells = set(target_shape.cells)

        if (same_color and len(source_shape.cells) == 1 and len(target_shape.cells) > 1):
            
            direction_steps = DIRECTIONS
            seed_row, seed_column = source_shape.cells[0]
            expected_cells = {(seed_row, seed_column)}
            extensions = []
            grid_height, grid_width = output_grid.shape

            for direction_name, (row_step, column_step) in direction_steps.items():
                adjacent_row = seed_row + row_step
                adjacent_column = seed_column + column_step

                if (adjacent_row < 0 or adjacent_row >= grid_height or adjacent_column < 0 or adjacent_column >= grid_width):
                    continue

                adjacent_cell = (adjacent_row, adjacent_column)
                if adjacent_cell not in target_cells:
                    continue

                ray_cells = []
                current_row = adjacent_row
                current_column = adjacent_column
                complete_ray = True

                while (0 <= current_row < grid_height and 0 <= current_column < grid_width):
                    current_cell = (current_row, current_column)
                    if current_cell not in target_cells:
                        complete_ray = False
                        break

                    ray_cells.append(current_cell)
                    current_row += row_step
                    current_column += column_step

                if complete_ray:
                    expected_cells.update(ray_cells)
                    extensions.append({
                        "direction": direction_name,
                        "stop_type": "grid_edge"
                    })

            if (len(extensions) > 0 and expected_cells == target_cells ):
                transformations.append({
                    "transformation_type": "object",
                    "transformation": "generate_from_seed",
                    "source_reference": self.get_object_reference(source_shape,input_shapes),
                    "color": source_shape.color,
                    "extensions": extensions,
                    "source_id": pair[0],
                    "target_id": pair[1] })

        return transformations


    def find_generate_from_seed_transformations(self, input_shapes: list[Shape],input_grid: np.ndarray,output_grid: np.ndarray) -> list[dict]:
       
        transformations = []

        transformations.extend(self.find_embedded_seed_transformations(input_shapes, input_grid,output_grid))

        transformations.extend(self.find_object_corner_seed_transformations(input_shapes, input_grid,output_grid))

        transformations.extend(self.find_aligned_object_seed_transformations(input_shapes,input_grid,output_grid))

        transformations.extend(self.find_aligned_spaced_seed_transformations(input_shapes,input_grid,output_grid))
        return transformations

    def find_aligned_spaced_seed_transformations(self,input_shapes: list[Shape],input_grid: np.ndarray, output_grid: np.ndarray) -> list[dict]:
        transformations = []
       
        if (len(input_shapes) > 0 and input_grid.shape == output_grid.shape):
            all_singletons = True

            for shape in input_shapes:
                if (len(shape.cells) != 1):
                    all_singletons = False
                    break


            if all_singletons:
                input_colors = set()

                for shape in input_shapes:
                    input_colors.add(shape.color)

                added_colors = set()
                for row in range(input_grid.shape[0]):
                    for column in range(input_grid.shape[1]):

                        if (input_grid[row, column] == 0 and output_grid[row, column] != 0 and output_grid[row, column] not in input_colors):
                            added_colors.add(int(output_grid[row, column]))

                if (len(added_colors) == 1):
                    generated_color = list(added_colors)[0]

                    actual_connector_cells = set()

                    for row in range(output_grid.shape[0]):
                        for column in range(output_grid.shape[1]):

                            if (output_grid[row, column] == generated_color):
                                actual_connector_cells.add((row, column))


                    max_distance = max(output_grid.shape[0],output_grid.shape[1])


                    for start_offset in range(1, max_distance + 1):

                        for line_type in ("point_to_point","both_points_to_midpoint","midpoint_to_both_points"):
                            connector_cells = set()

                            for first_index in range(len(input_shapes)):
                                first = input_shapes[first_index]
                                first_row, first_column = first.cells[0]

                                for second_index in range(first_index + 1, len(input_shapes)):
                                    second = input_shapes[second_index]
                                    second_row, second_column = second.cells[0]

                                    if (first_row == second_row):
                                        left_column = min(first_column,second_column)
                                        right_column = max( first_column,second_column)

                                        left_point = left_column + start_offset
                                        right_point = right_column - start_offset

                                        if (left_point > right_point):
                                            continue

                                        if (line_type == "point_to_point"):
                                            column = left_point

                                            while (column <= right_point):
                                                connector_cells.add((first_row, column))
                                                column += 2
                                        elif (line_type == "both_points_to_midpoint"):

                                            midpoint = (left_column + right_column) / 2

                                            column = left_point

                                            while (column <= midpoint):
                                                connector_cells.add( (first_row, column))
                                                column += 2

                                            column = right_point

                                            while (column >= midpoint):
                                                connector_cells.add((first_row, column))

                                                column -= 2

                                        elif (line_type == "midpoint_to_both_points"):

                                            midpoint = (left_column + right_column) / 2
                                            left_middle = int(np.floor(midpoint))
                                            right_middle = int(np.ceil(midpoint))

                                            column = left_middle

                                            while (column >= left_point):
                                                connector_cells.add((first_row, column))
                                                column -= 2

                                            column = right_middle

                                            while (column <= right_point):
                                                connector_cells.add( (first_row, column))
                                                column += 2

                                    elif (first_column == second_column):

                                        top_row = min(first_row,second_row)
                                        bottom_row = max(first_row,second_row)

                                        top_point = top_row + start_offset
                                        bottom_point = bottom_row - start_offset

                                        if (top_point > bottom_point):
                                            continue


                                        if (line_type == "point_to_point"):
                                            row = top_point

                                            while (row <= bottom_point):
                                                connector_cells.add((row, first_column))
                                                row += 2


                                        elif (line_type == "both_points_to_midpoint"):
                                            midpoint = (top_row + bottom_row) / 2

                                            row = top_point

                                            while (row <= midpoint):
                                                connector_cells.add((row, first_column))
                                                row += 2

                                            row = bottom_point

                                            while (row >= midpoint):
                                                connector_cells.add((row, first_column))

                                                row -= 2


                                        elif (line_type == "midpoint_to_both_points"):

                                            midpoint = (top_row + bottom_row) / 2
                                            top_middle = int(np.floor(midpoint))
                                            bottom_middle = int(np.ceil(midpoint))

                                            row = top_middle

                                            while (row >= top_point):
                                                connector_cells.add((row, first_column))
                                                row -= 2

                                            row = bottom_middle

                                            while (row <= bottom_point):
                                                connector_cells.add( (row, first_column))
                                                row += 2


                            if (connector_cells == actual_connector_cells):
                                transformations.append({
                                    "transformation_type": "object",
                                    "transformation": "generate_from_seed",
                                    "source_type": "aligned_spaced",
                                    "source_reference": {
                                        "cell_count": 1
                                    },
                                    "generated_color": generated_color,
                                    "spacing": 2,
                                    "start_offset": start_offset,
                                    "line_type": line_type,
                                    "stop_type": "matching_object"
                                })
        return transformations

    def find_aligned_object_seed_transformations(self,input_shapes: list[Shape],input_grid: np.ndarray,output_grid: np.ndarray) -> list[dict]:
        transformations = []

        if (input_grid.shape != output_grid.shape):
            return transformations

        changed = input_grid != output_grid

        if not np.any(changed):
            return transformations

        if np.any(input_grid[changed] != 0):
            return transformations

        generated_colors = np.unique(output_grid[changed])

        if (len(generated_colors) != 1):
            return transformations

        generated_color = int(generated_colors[0])

        predicted_grid = self.build_aligned_object_connections(input_grid,input_shapes,generated_color)

        if np.array_equal(predicted_grid, output_grid):

            transformations.append({
                "transformation_type": "object",
                "transformation": "generate_from_seed",
                "source_type": "aligned_objects",
                "source_reference": {
                    "same_color": True,
                    "same_pattern": True,
                },
                "generated_color": generated_color,
                "stop_type": "matching_object",
            })

        return transformations


    def build_aligned_spaced_connections( self,input_grid: np.ndarray,input_shapes: list[Shape],change: dict) -> np.ndarray:
        output_grid = input_grid.copy()

        generated_color = change["generated_color"]
        spacing = change["spacing"]
        start_offset = change["start_offset"]
        line_type = change["line_type"]

        for first_index in range(len(input_shapes)):
            first = input_shapes[first_index]

            if (len(first.cells) != 1):
                continue

            first_row, first_column = first.cells[0]
            for second_index in range(first_index + 1, len(input_shapes)):
                second = input_shapes[second_index]

                if (len(second.cells) != 1):
                    continue

                second_row, second_column = second.cells[0]

                if (first_row == second_row):

                    left_column = min(first_column, second_column)
                    right_column = max(first_column, second_column)

                    left_point = left_column + start_offset
                    right_point = right_column - start_offset

                    if (left_point > right_point):
                        continue


                    if (line_type == "point_to_point"):
                        column = left_point
                        while (column <= right_point):

                            if (output_grid[first_row, column] == 0):
                                output_grid[first_row, column] = generated_color

                            column += spacing
                    elif (line_type == "both_points_to_midpoint"):

                        midpoint = (left_column + right_column) / 2

                        column = left_point



                        while (column <= midpoint):

                            if (output_grid[first_row, column] == 0):
                                output_grid[first_row, column] = generated_color

                            column += spacing


                        column = right_point

                        while (column >= midpoint):
                            if (output_grid[first_row, column] == 0):
                                output_grid[first_row, column] = generated_color

                            column -= spacing

                    elif (line_type == "midpoint_to_both_points"):

                        midpoint = (left_column + right_column) / 2

                        left_middle = int(np.floor(midpoint))
                        right_middle = int(np.ceil(midpoint))

                        column = left_middle

                        while (column >= left_point):
                            if (output_grid[first_row, column] == 0):
                                output_grid[first_row, column] = generated_color

                            column -= spacing


                        column = right_middle

                        while (column <= right_point):
                            if (output_grid[first_row, column] == 0):
                                output_grid[first_row, column] = generated_color

                            column += spacing

                elif (first_column == second_column):

                    top_row = min(first_row, second_row)
                    bottom_row = max(first_row, second_row)

                    top_point = top_row + start_offset
                    bottom_point = bottom_row - start_offset

                    if (top_point > bottom_point):
                        continue
                    if (line_type == "point_to_point"):
                        row = top_point

                        while (row <= bottom_point):
                            if (output_grid[row, first_column] == 0):
                                output_grid[row, first_column] = generated_color

                            row += spacing
                    elif (line_type == "both_points_to_midpoint"):

                        midpoint = (top_row + bottom_row) / 2

                        row = top_point

                        while (row <= midpoint):
                            if (output_grid[row, first_column] == 0):
                                output_grid[row, first_column] = generated_color


                            row += spacing


                        row = bottom_point

                        while (row >= midpoint):

                            if (output_grid[row, first_column] == 0):
                                output_grid[row, first_column] = generated_color
                            row -= spacing
                    elif (line_type == "midpoint_to_both_points"):

                        midpoint = (top_row + bottom_row) / 2

                        top_middle = int(np.floor(midpoint))
                        bottom_middle = int(np.ceil(midpoint))

                        row = top_middle
                        while (row >= top_point):

                            if (output_grid[row, first_column] == 0):
                                output_grid[row, first_column] = generated_color

                            row -= spacing


                        row = bottom_middle

                        while (row <= bottom_point):
                            if output_grid[row, first_column] == 0:
                                output_grid[row, first_column] = generated_color

                            row += spacing


        return output_grid



    def build_aligned_object_connections(self,input_grid: np.ndarray, input_shapes: list[Shape], generated_color: int) -> np.ndarray:
        output_grid = input_grid.copy()

        for first_index in range(len(input_shapes)):
            first = input_shapes[first_index]

            for second_index in range(first_index + 1, len(input_shapes)):
                second = input_shapes[second_index]

                if (first.color != second.color or first.height != second.height or first.width != second.width):
                    continue

                if not np.array_equal(first.pattern, second.pattern):
                    continue


                matching_shape_between = False

                for shape in input_shapes:
                    if shape.object_id in (first.object_id, second.object_id):
                        continue

                    if (shape.color != first.color or shape.height != first.height or shape.width != first.width):
                        continue

                    if not np.array_equal(shape.pattern, first.pattern):
                        continue


                    if (first.right < second.left):
                        first_right_rows = [ cell[0] for cell in first.cells if cell[1] == first.right]
                        second_left_rows = [cell[0] for cell in second.cells if cell[1] == second.left]

                        connection_rows = set(first_right_rows).intersection(second_left_rows)

                        if (shape.left > first.right and shape.right < second.left):
                            shape_left_rows = [cell[0] for cell in shape.cells if cell[1] == shape.left]
                            shape_right_rows = [cell[0] for cell in shape.cells if cell[1] == shape.right]

                            for row in connection_rows:
                                if row in shape_left_rows and row in shape_right_rows:
                                    matching_shape_between = True
                                    break
                    elif (second.right < first.left):
                        second_right_rows = [cell[0] for cell in second.cells if cell[1] == second.right]
                        first_left_rows = [cell[0] for cell in first.cells  if cell[1] == first.left]

                        connection_rows = set(second_right_rows).intersection(first_left_rows)

                        if (shape.left > second.right and shape.right < first.left):
                            shape_left_rows = [cell[0] for cell in shape.cells if cell[1] == shape.left ]
                            shape_right_rows = [ cell[0] for cell in shape.cells if cell[1] == shape.right]

                            for row in connection_rows:
                                if row in shape_left_rows and row in shape_right_rows:
                                    matching_shape_between = True
                                    break


                    if matching_shape_between:
                        break

                    if (first.bottom < second.top):

                        first_bottom_columns = [cell[1] for cell in first.cells if cell[0] == first.bottom]
                        second_top_columns = [cell[1] for cell in second.cells if cell[0] == second.top]

                        connection_columns = set(first_bottom_columns).intersection(second_top_columns)

                        if (shape.top > first.bottom and shape.bottom < second.top):
                            shape_top_columns = [cell[1] for cell in shape.cells if cell[0] == shape.top]
                            shape_bottom_columns = [cell[1] for cell in shape.cells if cell[0] == shape.bottom]

                            for column in connection_columns:
                                if column in shape_top_columns and column in shape_bottom_columns:
                                    matching_shape_between = True
                                    break


                    elif (second.bottom < first.top):

                        second_bottom_columns = [cell[1] for cell in second.cells if cell[0] == second.bottom]
                        first_top_columns = [cell[1] for cell in first.cells if cell[0] == first.top]

                        connection_columns = set(second_bottom_columns).intersection(first_top_columns)

                        if (shape.top > second.bottom and shape.bottom < first.top):
                            shape_top_columns = [cell[1] for cell in shape.cells if cell[0] == shape.top]
                            shape_bottom_columns = [cell[1] for cell in shape.cells if cell[0] == shape.bottom]

                            for column in connection_columns:
                                if column in shape_top_columns and column in shape_bottom_columns:
                                    matching_shape_between = True
                                    break


                    if matching_shape_between:
                        break


                if matching_shape_between:
                    continue


                if (first.right < second.left):

                    first_right_cells = [cell for cell in first.cells if cell[1] == first.right]
                    second_left_cells = [cell for cell in second.cells if cell[1] == second.left]

                    for first_point in first_right_cells:
                        for second_point in second_left_cells:

                            if (first_point[0] != second_point[0]):
                                continue

                            row = first_point[0]

                            for column in range(first_point[1] + 1,second_point[1]):
                                if (output_grid[row, column] == 0):
                                    output_grid[row, column] = generated_color

                elif (second.right < first.left):

                    second_right_cells = [cell for cell in second.cells if cell[1] == second.right]
                    first_left_cells = [cell for cell in first.cells if cell[1] == first.left]

                    for second_point in second_right_cells:
                        for first_point in first_left_cells:

                            if (second_point[0] != first_point[0]):
                                continue

                            row = second_point[0]

                            for column in range(second_point[1] + 1,first_point[1]):
                                if (output_grid[row, column] == 0):
                                    output_grid[row, column] = generated_color


                if (first.bottom < second.top):

                    first_bottom_cells = [cell for cell in first.cells if cell[0] == first.bottom]
                    second_top_cells = [cell for cell in second.cells if cell[0] == second.top]

                    for first_point in first_bottom_cells:
                        for second_point in second_top_cells:

                            if (first_point[1] != second_point[1]):
                                continue

                            column = first_point[1]

                            for row in range(first_point[0] + 1,second_point[0]):
                                if (output_grid[row, column] == 0):
                                    output_grid[row, column] = generated_color

                elif (second.bottom < first.top):

                    second_bottom_cells = [cell for cell in second.cells if cell[0] == second.bottom]
                    first_top_cells = [cell for cell in first.cells if cell[0] == first.top]

                    for second_point in second_bottom_cells:
                        for first_point in first_top_cells:

                            if (second_point[1] != first_point[1]):
                                continue

                            column = second_point[1]

                            for row in range(second_point[0] + 1, first_point[0]):
                                if (output_grid[row, column] == 0):
                                    output_grid[row, column] = generated_color

        return output_grid



    def find_embedded_seed_transformations(self,input_shapes: list[Shape],input_grid: np.ndarray,output_grid: np.ndarray) -> list[dict]:
        
        transformations = []

        if (len(input_shapes) > 0 ):

            if input_grid.shape == output_grid.shape:
                for row in range(input_grid.shape[0]):
                    for column in range(input_grid.shape[1]):

                        input_color = input_grid[row, column]
                        output_color = output_grid[row, column]

                        if input_color == 0:
                            continue

                        if input_color != output_color:
                            continue

                        ray_color = int(input_color)

                        for direction in ("up", "down", "left", "right"):
                            row_step, column_step = DIRECTIONS[direction]

                            generated_grid = input_grid.copy()
                            painted_cells = 0

                            current_row = row + row_step
                            current_column = column + column_step

                            while (  0 <= current_row < input_grid.shape[0] and 0 <= current_column < input_grid.shape[1]):

                                if(generated_grid[current_row, current_column] == 0):
                                    generated_grid[current_row, current_column] = ray_color
                                    painted_cells += 1

                                current_row += row_step
                                current_column += column_step

                            if painted_cells == 0:
                                continue

                            if not np.array_equal(
                                generated_grid,
                                output_grid,
                            ):
                                continue


                            transformations.append({
                                "transformation_type": "object",
                                "transformation": "generate_from_seed",
                                "source_type": "embedded",
                                "source_reference": {"cell_count": 1,},
                                "direction": direction,
                                "stop_type": "grid_edge",
                                "source_color": ray_color})

        return transformations

    def find_object_corner_seed_transformations(self, input_shapes: list[Shape],input_grid: np.ndarray,output_grid: np.ndarray) -> list[dict]:
        
        transformations = []
        if (len(input_shapes) > 0):

            if input_grid.shape == output_grid.shape:

                    corner_rules = [
                        {
                            "color": 1,
                            "corner": "top_left",
                            "direction": "upper_left",
                            "row_step": -1,
                            "column_step": -1,
                        },
                        {
                            "color": 2,
                            "corner": "bottom_right",
                            "direction": "lower_right",
                            "row_step": 1,
                            "column_step": 1,
                        },
                    ]

                    for rule in corner_rules:
                        for shape in input_shapes:

                            if (shape.color != rule["color"]):
                                
                                continue

                            if (shape.height != 2 or shape.width != 2 ):
                                continue

                            if(rule["corner"] == "top_left"):
                                start_row = shape.top
                                start_column = shape.left

                            else:
                                start_row = shape.bottom
                                start_column = shape.right

                            current_row = start_row + rule["row_step"]
                            current_column = start_column + rule["column_step"]

                            added_cells = 0

                            while (0 <= current_row < input_grid.shape[0] and 0 <= current_column < input_grid.shape[1]):

                                if (input_grid[current_row, current_column] == 0 and output_grid[current_row, current_column] == shape.color):
                                   
                                    added_cells += 1

                                current_row += rule["row_step"]
                                current_column += rule["column_step"]

                            if added_cells == 0:
                                continue

                            
                            transformations.append({
                                "transformation_type": "object",
                                "transformation": "generate_from_seed",
                                "source_type": "object_corner",
                                "source_reference": {
                                    "color": shape.color,
                                    "height": shape.height,
                                    "width": shape.width,
                                    "cell_count": len(shape.cells),
                                },
                                "corner": rule["corner"],
                                "direction": rule["direction"],
                                "stop_type": "grid_edge"})
                           

        return transformations


    def find_expand_object_transformations( self,input_shapes: list[Shape], output_grid: np.ndarray ) -> list[dict]:
        
        transformations = []

        if (len(input_shapes) > 0):
            all_singletons = True

            for shape in input_shapes:
                if (len(shape.cells) != 1):
                    all_singletons = False
                    break

            if all_singletons:
                input_colors = []

                for shape in input_shapes:
                    if shape.color not in input_colors:
                        input_colors.append(shape.color)

                if (len(input_colors) == 2):
                    surround_match = True
                    for shape in input_shapes:

                        row, column = shape.cells[0]

                        if (output_grid[row, column] != shape.color):
                            surround_match = False
                            break

                        if (shape.color == input_colors[0]):
                            surround_color = input_colors[1]
                        else:
                            surround_color = input_colors[0]

                        for row_step in (-1, 0, 1):
                            for column_step in (-1, 0, 1):

                                if (row_step == 0 and column_step == 0):
                                    continue

                                new_row = row + row_step
                                new_column = column + column_step

                                if (new_row < 0 or new_row >= output_grid.shape[0]
                                    or new_column < 0 or new_column >= output_grid.shape[1]):
                                    continue

                                if (output_grid[new_row, new_column] != surround_color):
                                    surround_match = False
                                    break

                            if not surround_match:
                                break

                        if not surround_match:
                            break

                    if surround_match:
                        transformations.append({
                            "transformation_type": "object",
                            "transformation": "expand_object",
                            "expand_type": "surround",
                            "source_reference": {
                                "scope": "all",
                                "cell_count": 1
                            },
                            "target_color_source": "other_input_color",
                            "distance": 1
                        })
            first_shape = input_shapes[0]
            
            same_source_pattern = True

            for shape in input_shapes:
                if (shape.height != first_shape.height or shape.width != first_shape.width or 
                    len(shape.cells) != len(first_shape.cells) or shape.color != first_shape.color  ):
                    same_source_pattern = False
                    break

            if same_source_pattern:

                output_colors = np.unique(output_grid)
                non_background_colors = []

                for color in output_colors:
                    if color != 0:
                        non_background_colors.append(int(color))

                if (len(non_background_colors) == 1):

                    target_color = non_background_colors[0]

                    grid_height, grid_width = output_grid.shape
                    max_distance = max(grid_height, grid_width)

                    for distance in range(1, max_distance + 1):

                        expected_cells = set()
                        for shape in input_shapes:
                            for row, column in shape.cells:

                                for row_step in range(-distance, distance + 1):

                                    for column_step in range(-distance, distance + 1):
                                        new_row = row + row_step
                                        new_column = column + column_step

                                        if ( 0 <= new_row < grid_height and 0 <= new_column < grid_width):
                                            
                                            expected_cells.add((new_row, new_column))

                        actual_cells = set()

                        for row in range(grid_height):
                            for column in range(grid_width):
                                if (output_grid[row, column] == target_color):
                                    actual_cells.add((row, column))

                        if expected_cells == actual_cells:
                            transformations.append({
                                "transformation_type": "object",
                                "transformation": "expand_object",
                                "source_reference": {
                                    "scope": "all_matching",
                                    "height": first_shape.height,
                                    "width": first_shape.width,
                                    "cell_count": len(first_shape.cells),
                                    "color": first_shape.color,
                                },
                                "target_color": target_color,
                                "distance": distance
                            })

                            break

        return transformations


    def find_move_to_object_transformations( self,input_shapes: list[Shape],  output_shapes: list[Shape], output_grid: np.ndarray,input_object_relationships: list[dict]) -> list[dict]:
        
        transformations = []

        if(len(input_shapes) > 0):
            for source_shape in input_shapes:

                if (len(source_shape.cells) != 1):
                    continue

                source_relationships = []

                for relationship in input_object_relationships:
                    if (relationship["source_id"] == source_shape.object_id):
                        source_relationships.append(relationship)

                for relationship in source_relationships:
                    if (relationship["relationship_type"] != "color"):
                        continue

                    if (relationship["relationship_degree"] != "same_color"):
                        continue

                    target_id = relationship["target_id"]

                    target_shape = None

                    for shape in input_shapes:
                        if (shape.object_id == target_id):
                            target_shape = shape
                            
                            break

                    if target_shape is None:
                        continue

                    # Don't treat another single-cell object as the movement target.
                    if len(target_shape.cells) == 1:
                        continue

                    source_row, source_column = source_shape.cells[0]

                    moved_row = None
                    moved_column = None
                    move_direction = None

                    if(target_shape.left == target_shape.right and target_shape.top <= source_row <= target_shape.bottom):
                        if (source_column < target_shape.left):
                            moved_row = source_row
                            moved_column = target_shape.left - 1
                            move_direction = "right"

                        elif (source_column > target_shape.right):
                            moved_row = source_row
                            moved_column = target_shape.right + 1
                            move_direction = "left"

                    elif (target_shape.top == target_shape.bottom and target_shape.left <= source_column <= target_shape.right ):
                        
                        if (source_row < target_shape.top):
                            moved_row = target_shape.top - 1
                            moved_column = source_column
                            move_direction = "down"


                        elif (source_row > target_shape.bottom):

                            moved_row = target_shape.bottom + 1
                            moved_column = source_column
                            move_direction = "up"

                    if (moved_row is not None and moved_column is not None and 0 <= moved_row < output_grid.shape[0]  and 0 <= moved_column < output_grid.shape[1]
                        and output_grid[moved_row, moved_column] == source_shape.color):
                       
                        transformations.append({
                            "transformation_type": "object",
                            "transformation": "move_to_object",
                            "source_reference": {
                                "cell_count": 1,
                            },
                            "target_relationship": {
                                "relationship_type": relationship["relationship_type"],
                                "relationship_degree": relationship["relationship_degree"],
                            },
                            "stop_type": "before_target",
                            "distance": 1,
                            "source_id": source_shape.object_id,
                            "target_id": target_shape.object_id
                        })

            for source_shape in input_shapes:

                moved_output_shape = None

                for output_shape in output_shapes:

                    if source_shape.color != output_shape.color or source_shape.pattern.shape != output_shape.pattern.shape:
                        continue


                    if not np.array_equal(source_shape.pattern, output_shape.pattern):
                        continue

                    if (source_shape.top == output_shape.top and source_shape.left == output_shape.left):
                        continue

                    moved_output_shape = output_shape
                    break

                if moved_output_shape is None:
                    continue


                for target_shape in input_shapes:

                    if (target_shape.object_id == source_shape.object_id):
                        continue

                    target_is_stationary = False

                    for output_shape in output_shapes:

                        if(target_shape.color != output_shape.color):
                            continue

                        if not np.array_equal(target_shape.pattern, output_shape.pattern):
                            continue

                        if (target_shape.top == output_shape.top and target_shape.left == output_shape.left ):
                            target_is_stationary = True
                            break

                    if not target_is_stationary:
                        continue

                    row_step = 0
                    column_step = 0

                    if (target_shape.top > source_shape.top):
                        row_step = 1
                    elif (target_shape.top < source_shape.top):
                        row_step = -1

                    if (target_shape.left > source_shape.left):
                        column_step = 1
                    elif (target_shape.left < source_shape.left):
                        column_step = -1

                    expected_row = source_shape.top + row_step
                    expected_column = source_shape.left + column_step

                    if (moved_output_shape.top == expected_row and moved_output_shape.left == expected_column ):
                        transformations.append({
                            "transformation_type": "object",
                            "transformation": "move_to_object",
                            "source_reference": {
                                "color": source_shape.color,
                                "cell_count": len(source_shape.cells),
                            },
                            "target_reference": {
                                "color": target_shape.color,
                                "cell_count": len(target_shape.cells),
                            },
                            "move_type": "step",
                            "distance": 1,
                            "source_id": source_shape.object_id,
                            "target_id": target_shape.object_id})

        return transformations


    def get_input_output_transformations(self, input_shapes: list[Shape], output_shapes: list[Shape],input_object_relationships: list[dict],input_output_relationships: list[dict], input_grid: np.ndarray, output_grid: np.ndarray) -> list[dict]:
        transformations = []
        relationship_pairs = {}
        input_shapes_map = {}
        output_shapes_map = {}

        for relationship in input_output_relationships:
            source_id = relationship["source_id"]
            target_id = relationship["target_id"]
            

            for shape in input_shapes:
                input_shapes_map[shape.object_id] = shape

            for shape in output_shapes:
                output_shapes_map[shape.object_id] = shape

            pair = (source_id, target_id)
            if pair not in relationship_pairs:
                relationship_pairs[pair] = []
            relationship_pairs[pair].append(relationship)

        for pair, relationships in relationship_pairs.items():
            same_color = False
            different_color = False
            same_shape = False

            for relationship in relationships:
                if(relationship["relationship_type"] == "color" and relationship["relationship_degree"] == "same_color"):
                    same_color = True
                elif(relationship["relationship_type"] == "color" and relationship["relationship_degree"] == "different_color"):
                    different_color = True
                if(relationship["relationship_type"] == "shape" and relationship["relationship_degree"] == "same"):
                    same_shape = True

            source_shape = input_shapes_map[pair[0]]
            target_shape = output_shapes_map[pair[1]]

            transformations.extend(self.find_basic_object_transformations(pair, source_shape, target_shape,same_color,different_color,
                    same_shape,input_shapes,  input_grid,output_grid ))

            transformations.extend(self.find_simple_seed_transformations(pair,source_shape, target_shape, same_color,input_shapes,output_grid))
            
        transformations.extend(self.find_expand_object_transformations(input_shapes, output_grid) )

        transformations.extend(self.find_move_to_object_transformations(input_shapes,output_shapes,output_grid, input_object_relationships ))

        transformations.extend( self.find_generate_from_seed_transformations(input_shapes,input_grid, output_grid))

        transformations.extend(self.find_enclosed_shape_transformations(input_grid,output_grid,input_shapes))

        transformations.extend(self.find_slot_move_transformations(input_grid,output_grid,input_shapes))
        return transformations

    def get_object_to_object_relationships(self, shapes: list[Shape], target_shapes: list[Shape] = None) -> list[dict]:

        relationships = []
        if target_shapes is None:
            target_shapes = shapes
            same_source = True
        else:
            same_source = False

        for source_shape in shapes:
            for target_shape in target_shapes:

                if (same_source and source_shape.id == target_shape.id):
                    continue

                if same_source:
                    position_relationships = self.get_object_object_positions(source_shape, target_shape)
                    relationships.extend(position_relationships)

                
                region_relationships = self.get_object_object_regions(source_shape, target_shape)
                relationships.extend(region_relationships)

                color_relationships = self.get_object_object_colors(source_shape, target_shape)
                relationships.extend(color_relationships)

                shape_relationships = self.get_object_object_shapes(source_shape, target_shape)
                relationships.extend(shape_relationships)

        return relationships

    

    def get_object_object_shapes(self, source_shape: Shape, target_shape: Shape):
        shape_relationships =[]
        source_pattern = source_shape.pattern
        target_pattern = target_shape.pattern
        source_flipped = np.fliplr(source_pattern)

        relationship_degrees = [
            ("same", source_pattern),
            ("rotation_90", np.rot90(source_pattern, 1)),
            ("rotation_180", np.rot90(source_pattern, 2)),
            ("rotation_270", np.rot90(source_pattern, 3)),
            ("flipped_h", source_flipped),
            ("flipped_v", np.flipud(source_pattern)),
            ("flipped_h_rotation_90", np.rot90(source_flipped, 1)),
            ("flipped_h_rotation_270", np.rot90(source_flipped, 3))
        ]

        for degree, transformed in relationship_degrees:
            if(np.array_equal(transformed, target_pattern)):
                shape_relationships.append({
                    "source_item": "object",
                    "source_id": source_shape.object_id,
                    "relationship_type": "shape",
                    "relationship_degree": degree,
                    "target_item": "object",
                    "target_id": target_shape.object_id
                })  


                if ("same" == degree):
                    return shape_relationships    

        return shape_relationships


    def get_object_object_colors(self, source_shape: Shape, target_shape: Shape):
        color_relationships = []

        if (source_shape.color == target_shape.color):
            relationship_degree = "same_color"
        else:
            relationship_degree = "different_color"

        color_relationships.append({
            "source_item": "object",
            "source_id": source_shape.object_id,
            "relationship_type": "color",
            "relationship_degree": relationship_degree,
            "target_item": "object",
            "target_id": target_shape.object_id})

        return color_relationships



    def get_object_object_regions(self, source_shape: Shape, target_shape: Shape):

        region_relationships = []
        if (source_shape.region_id is not None and target_shape.region_id is not None and source_shape.region_id == target_shape.region_id ):
            
            region_relationships.append({
                "source_item": "object",
                "source_id": source_shape.object_id,
                "relationship_type": "region",
                "relationship_degree": "same_region",
                "target_item": "object",
                "target_id": target_shape.object_id
            })

        return region_relationships

    
    def get_object_object_positions(self, source_shape: Shape, target_shape: Shape):

        position_relationships = []

        if(source_shape.right < target_shape.left):
            position_relationships.append({
                "source_item": "object",
                "source_id": source_shape.object_id,
                "relationship_type": "position",
                "relationship_degree": "left_of",
                "target_item": "object",
                "target_id": target_shape.object_id
            })


        if(source_shape.left > target_shape.right):
            position_relationships.append({
                "source_item": "object",
                "source_id": source_shape.object_id,
                "relationship_type": "position",
                "relationship_degree": "right_of",
                "target_item": "object",
                "target_id": target_shape.object_id
            })


        if source_shape.bottom < target_shape.top:
            position_relationships.append({
                "source_item": "object",
                "source_id": source_shape.object_id,
                "relationship_type": "position",
                "relationship_degree": "above",
                "target_item": "object",
                "target_id": target_shape.object_id
            })

        if source_shape.top > target_shape.bottom:
            position_relationships.append({
                "source_item": "object",
                "source_id": source_shape.object_id,
                "relationship_type": "position",
                "relationship_degree": "below",
                "target_item": "object",
                "target_id": target_shape.object_id
            })

        return position_relationships


    def get_shape_regions(self, shapes: list[Shape], regions:list[dict]):

        for shape in shapes:
            shape.region_id = None

            for region in regions:
                contains_shape = (shape.top >= region["parent_top"] and shape.bottom <= region["parent_bottom"]
                    and shape.left >= region["parent_left"]  and shape.right <= region["parent_right"] )

                if contains_shape:
                    shape.region_id = region["grid_id"]
                    break


    def get_grid_regions(self, grid: np.ndarray, parent_grid_id: str, shapes: list[Shape], relationships: list[dict]) -> list[dict]:
        # TODO figure out how to properly handle cross grid dividers, my dumbass forgot that we're identifying objects by colors
        # maybe something like if goes across grid with consistent width, except at intersection point then it's a multi-region divider
        # i dunno, but that might work. crap, what if we have different colors that cross but act as divider. dang this is annoying
        full_divider_rows = []
        full_divider_columns = []

        for row in range(grid.shape[0]):
            row_values = np.unique(grid[row, :])

            if (len(row_values) == 1 and row_values[0] != 0):
                full_divider_rows.append(row)


        for column in range(grid.shape[1]):
            column_values = np.unique(grid[:, column])

            if (len(column_values) == 1 and column_values[0] != 0):
                full_divider_columns.append(column)

        regions = []
        vertical_dividers = []
        horizontal_dividers = []
        region_number = 1
        for relationship in relationships:
            if(relationship["relationship"] != "divides_grid"):
                continue

            divider = None

            for shape in shapes:
                if(shape.object_id == relationship["source_id"]):
                    divider = shape
                    break

            if divider is None:
                continue

            if (relationship["orientation"] == "vertical"):
                vertical_dividers.append(divider)
            elif(relationship["orientation"] == "horizontal"):
                horizontal_dividers.append(divider)

        if (not vertical_dividers and not horizontal_dividers and (full_divider_rows or full_divider_columns)):

            row_splits = []
            column_splits = []

            start_row = 0

            for divider_row in full_divider_rows:

                if (start_row <= divider_row - 1):
                    row_splits.append((start_row, divider_row - 1))

                start_row = divider_row + 1

            if (start_row <= grid.shape[0] - 1):
                row_splits.append((start_row, grid.shape[0] - 1))
            start_column = 0

            for divider_column in full_divider_columns:

                if (start_column <= divider_column - 1):
                    column_splits.append((start_column, divider_column - 1))
                start_column = divider_column + 1

            if (start_column <= grid.shape[1] - 1):
                column_splits.append((start_column, grid.shape[1] - 1))


            if not row_splits:
                row_splits = [(0, grid.shape[0] - 1)]

            if not column_splits:
                column_splits = [ (0, grid.shape[1] - 1)]


            for row_start, row_end in row_splits:
                for column_start, column_end in column_splits:

                    region_grid = grid[row_start:row_end + 1, column_start:column_end + 1]
                    region_id = (parent_grid_id+ "_region_"+ str(region_number))

                    regions.append(
                        self.analyze_grid(
                            region_grid,
                            region_id,
                            "region",
                            parent_grid_id,
                            row_start,
                            row_end,
                            column_start,
                            column_end
                        )
                    )

                    region_number += 1

            return regions


        if not vertical_dividers and not horizontal_dividers:
            return []

        vertical_dividers.sort(key=lambda shape: shape.left)
        horizontal_dividers.sort(key=lambda shape: shape.top)

        row_splits = self.get_row_splits(grid, horizontal_dividers)
        column_splits = self.get_column_splits(grid, vertical_dividers)

        for row_start, row_end in row_splits:
            for column_start,column_end in column_splits:
                region_grid = grid[row_start:row_end+1, column_start:column_end+1]
                region_id = (parent_grid_id+"_region_"+str(region_number))
                regions.append(self.analyze_grid(region_grid, region_id, "region", parent_grid_id, row_start, row_end, column_start, column_end))
                region_number +=1
       

        return regions
    

    def get_row_splits(self, grid:np.ndarray, horizontal_dividers: list[Shape]) -> list[tuple[int,int]]:
        row_splits = []
        start_row = 0

        for divider in horizontal_dividers:
            end_row = divider.top-1

            if (start_row <= end_row):
                row_splits.append((start_row, end_row))

            start_row = divider.bottom+1

        if(start_row <= grid.shape[0] -1):
            row_splits.append((start_row, grid.shape[0]-1))

        return row_splits

    

    def get_column_splits(self, grid:np.ndarray, vertical_dividers: list[Shape]) -> list[tuple[int,int]]:
        
        column_splits = []
        start_column = 0

        for divider in vertical_dividers:
            end_column = divider.left-1

            if (start_column <= end_column):
                column_splits.append((start_column, end_column))

            start_column = divider.right+1

        if(start_column <= grid.shape[1] -1):
            column_splits.append((start_column, grid.shape[1]-1))

        return column_splits


    def get_object_grid_relationships(self, grid: np.ndarray, shapes: list[Shape]) -> list[dict]:
        relationships = []

        for shape in shapes:
            fills_grid = (shape.top == 0 and shape.bottom == grid.shape[0]-1 and shape.left == 0 and shape.right ==grid.shape[1]-1)

            if fills_grid:
                relationship = {
                    "source_item": "object",
                    "source_id": shape.object_id,
                    "relationship": "fills_grid",
                    "target_item": "grid"
                }
                relationships.append(relationship)

            divides_grid_vertical = (shape.top == 0 and shape.bottom == grid.shape[0] - 1 and shape.width == 1 and shape.left > 0 and shape.right < grid.shape[1] - 1)
            
            if divides_grid_vertical:
                relationship = {
                    "source_item": "object",
                    "source_id": shape.object_id,
                    "relationship": "divides_grid",
                    "target_item": "grid",
                    "orientation": "vertical",
                    "region_count": 2
                }
                relationships.append(relationship)

            divides_grid_horizontal = (shape.top > 0 and shape.bottom < grid.shape[0] - 1 and shape.height == 1 and shape.left == 0 and shape.right == grid.shape[1] - 1)
            
            if divides_grid_horizontal:
                relationship = {
                    "source_item": "object",
                    "source_id": shape.object_id,
                    "relationship": "divides_grid",
                    "target_item": "grid",
                    "orientation": "horizontal",
                    "region_count": 2
                }
                relationships.append(relationship)

        return relationships
    

    def identify_shapes(self, grid: np.ndarray, parent_grid_id: str, connections: int = 8) -> list[Shape]:

        shapes = []
        visited_cells = set()
        shape_id = 1

        if connections == 4:
            connection_points = [(-1, 0),(0, -1),(0, 1),(1, 0)]
        elif connections == 8:
            connection_points = [(-1,-1), (-1,0), (-1,1),
                             (0,-1), (0,1),
                             (1,-1), (1,0), (1,1)]

        for row in range(grid.shape[0]):
            for column in range(grid.shape[1]):
                if(grid[row,column] == 0):
                    continue
                elif(row,column) in visited_cells:
                    continue

                color = grid[row,column].item()

                cells = []
                connection_stack = [(row,column)]
                visited_cells.add((row,column))

                while connection_stack:
                    current_cell = connection_stack.pop()
                    cells.append(current_cell)

                    for row_shift, column_shift in connection_points:
                        
                        adjacent_row = current_cell[0] + row_shift
                        adjacent_column = current_cell[1] + column_shift
                        adjacent_cell = (adjacent_row, adjacent_column)

                        if(adjacent_row < 0 or adjacent_row >= grid.shape[0] or adjacent_column < 0 or adjacent_column >= grid.shape[1]):
                            continue
                        elif(adjacent_cell) in visited_cells:
                            continue
                        elif grid[adjacent_row,adjacent_column] != color:
                            continue

                        visited_cells.add(adjacent_cell)
                        connection_stack.append(adjacent_cell)

                boundaries = self.get_shape_boundaries(cells)
                pattern = np.zeros((boundaries["height"],boundaries["width"]), dtype=int)
                for cell_row, cell_column in cells:
                    pattern[cell_row - boundaries["top"], cell_column - boundaries["left"]] = 1

                shape = Shape(
                    id=shape_id,
                    object_id=parent_grid_id + "_object_" + str(shape_id),
                    parent_grid_id=parent_grid_id,
                    color=color,
                    cells=cells,
                    pattern=pattern,
                    top=boundaries["top"],
                    bottom=boundaries["bottom"],
                    left=boundaries["left"],
                    right=boundaries["right"],
                    height=boundaries["height"],
                    width=boundaries["width"],
                    is_hollow=False,
                )
                shape.is_hollow = self.is_hollow(grid, shape)
                shapes.append(shape)

                shape_id +=1
        return shapes

    def apply_grid_transform( self, grid: np.ndarray,  transform_name: str) -> np.ndarray:

        if (transform_name == "same"):
            return grid.copy()

        if (transform_name == "flipped_h"):
            return np.fliplr(grid).copy()

        if (transform_name == "flipped_v"):
            return np.flipud(grid).copy()

        if (transform_name == "rotation_90"):
            return np.rot90(grid, 1).copy()

        if (transform_name == "rotation_180"):
            return np.rot90(grid, 2).copy()

        if (transform_name == "rotation_270"):
            return np.rot90(grid, 3).copy()

        return grid.copy()
    

    def get_cross_cell_features(self,grid: np.ndarray,row: int, column: int) -> tuple:
        height = grid.shape[0]
        width = grid.shape[1]

        own_color = int(grid[row, column])

        
        up_color = -1
        down_color = -1
        left_color = -1
        right_color = -1

        if (row > 0):
            up_color = int(grid[row - 1, column])

        if (row < height - 1):
            down_color = int(grid[row + 1, column])

        if (column > 0):
            left_color = int(grid[row, column - 1])

        if (column < width - 1):
            right_color = int(grid[row, column + 1])

        return (own_color,up_color, down_color, left_color, right_color)


    def get_cell_rule_candidates( self,features: tuple,output_color: int ) -> list[str]:
        
        (  own_color,
            up_color,
            down_color,
            left_color,
            right_color,
            hollow_state,
            left_ray_color,
            right_ray_color) = features

        rule_candidates = []

        if (output_color == own_color):
            rule_candidates.append("own")

        if (output_color == up_color):
            rule_candidates.append("up")

        if (output_color == down_color):
            rule_candidates.append("down")

        if (output_color == left_color):
            rule_candidates.append("left")

        if( output_color == right_color):
            rule_candidates.append("right")

        if( output_color == 0):
            rule_candidates.append("background")

        if (left_ray_color != -1 and output_color == left_ray_color):
            rule_candidates.append("left_ray")

        if (right_ray_color != -1 and output_color == right_ray_color):
            rule_candidates.append("right_ray")

        rule_candidates.append("literal_" + str(output_color))


        return rule_candidates

    

    def learn_combined_cell_rule_table(self,training_analyses: list[ProblemAnalysis]) -> dict:
        
        combined_rule_table = {}

        for analysis in training_analyses:
            training_rule_table = self.learn_cell_rule_table( analysis.input_grid,analysis.output_grid,analysis.input_shapes)

            for rule_key, rule_candidates in training_rule_table.items():
                if rule_key not in combined_rule_table:
                    combined_rule_table[rule_key] = set(rule_candidates)
                else:
                    combined_rule_table[rule_key] = (combined_rule_table[rule_key] & rule_candidates)

        return combined_rule_table
    

    def predict_cell_from_rule_table(self, features: tuple, rule_table: dict) -> int | None:

        rule_key = self.get_cell_rule_key(features)

        if rule_key not in rule_table:
            return None

        rule_candidates = rule_table[rule_key]

        if len(rule_candidates) == 0:
            return None

        (own_color,
            up_color,
            down_color,
            left_color,
            right_color,
            hollow_state,
            left_ray_color,
            right_ray_color
        ) = features

        relational_colors = [
            ("own", own_color),
            ("up", up_color),
            ("down", down_color),
            ("left", left_color),
            ("right", right_color),
            ("left_ray", left_ray_color),
            ("right_ray", right_ray_color),
            ("background", 0)
        ]

        for explanation_name, color in relational_colors:
            if (explanation_name in rule_candidates and color != -1):
                return int(color)

        for explanation in sorted(rule_candidates):
            if (explanation.startswith("literal_")):
                return int(explanation[len("literal_"):])


        return None

    

    def predict_grid_from_rule_table(self,input_grid: np.ndarray,input_shapes: list[Shape],rule_table: dict) -> np.ndarray | None:

        predicted_grid = input_grid.copy()

        for row in range(input_grid.shape[0]):
            for column in range(input_grid.shape[1]):
                features = self.get_fallback_cell_features(input_grid,input_shapes,row,column)

                predicted_color = self.predict_cell_from_rule_table(features,rule_table)

                if predicted_color is None:
                    return None

                predicted_grid[row, column] = predicted_color

        return predicted_grid



    def get_unseen_cell_features(self, input_grid: np.ndarray, input_shapes: list[Shape], rule_table: dict) -> list[dict]:

        unseen_features = []

        for row in range(input_grid.shape[0]):

            for column in range(input_grid.shape[1]):

                features = self.get_fallback_cell_features(input_grid,input_shapes,row,column)

                rule_key = self.get_cell_rule_key(features)

                if rule_key not in rule_table:
                    unseen_features.append({"position": (row, column), "features": features})

        return unseen_features

    def get_color_state(self,color: int ) -> int:

        if (color == -1):
            return -1

        if (color == 0):
            return 0

        else:
            return 1


    def get_cell_rule_key(self,features: tuple) -> tuple:

        ( own_color,
            up_color,
            down_color,
            left_color,
            right_color,
            hollow_state,
            left_ray_color,
            right_ray_color
        ) = features

        own_state = self.get_color_state(own_color)
        up_state = self.get_color_state(up_color)
        down_state = self.get_color_state(down_color)
        left_state = self.get_color_state(left_color)
        right_state = self.get_color_state(right_color)
        left_ray_state = self.get_color_state(left_ray_color)
        right_ray_state = self.get_color_state(right_ray_color)

        rays_match = 0

        if (left_ray_color != -1 and right_ray_color != -1 and left_ray_color == right_ray_color ):
            rays_match = 1

        return (own_state,
            up_state,
            down_state,
            left_state,
            right_state,
            hollow_state,
            left_ray_state,
            right_ray_state,
            rays_match)



    def predict_with_cell_rule_fallback(self, training_analyses: list[ProblemAnalysis],test_analysis: ProblemAnalysis) -> np.ndarray | None:

        rule_table = self.learn_combined_cell_rule_table(training_analyses)

        if not self.cell_rule_table_is_valid(rule_table):
            return None

        for analysis in training_analyses:
            predicted_training_grid = self.predict_grid_from_rule_table(analysis.input_grid,analysis.input_shapes,rule_table)

            if predicted_training_grid is None:
                return None

            if not np.array_equal( predicted_training_grid,analysis.output_grid):
                return None

        predicted_test_grid = self.predict_grid_from_rule_table(test_analysis.input_grid,test_analysis.input_shapes,rule_table)


        if predicted_test_grid is None:
            return None

        return predicted_test_grid

    

    def find_tile_transformations(self,input_grid: np.ndarray, output_grid: np.ndarray ) -> dict | None:

        input_height, input_width = input_grid.shape
        output_height, output_width = output_grid.shape

        if (output_height % input_height != 0):
            return None

        if (output_width % input_width != 0):
            return None

        tile_rows = output_height // input_height
        tile_columns = output_width // input_width

        if tile_rows == 1 and tile_columns == 1:
            return None

        transform_names = ["same","flipped_h", "flipped_v","rotation_90", "rotation_180","rotation_270"]

        tile_transformations = []
        tile_transformation_variants = []

        for tile_row in range(tile_rows):
            layout_row = []
            variants_row = []

            for tile_column in range(tile_columns):
                row_start = tile_row * input_height
                row_end = row_start + input_height

                column_start = tile_column * input_width
                column_end = column_start + input_width

                output_tile = output_grid[row_start:row_end,column_start:column_end]

                matching_transforms = []

                for transform_name in transform_names:
                    transformed_input = self.apply_grid_transform(input_grid,transform_name)

                    if (transformed_input.shape != output_tile.shape):
                        continue

                    if np.array_equal(transformed_input,output_tile):

                        matching_transforms.append(transform_name)

                if not matching_transforms:
                    return None

                layout_row.append(matching_transforms[0])
                variants_row.append(matching_transforms)

            tile_transformations.append(layout_row)
            tile_transformation_variants.append(variants_row)

        predicted_output = self.apply_tile_transformations(input_grid,tile_transformations)

        if predicted_output is None:
            return None

        if not np.array_equal(predicted_output, output_grid):
            return None

        return {"change_type": "tile_transformation","tile_transformations": tile_transformations,"tile_transformation_variants": tile_transformation_variants}


    def apply_tile_transformations(self,input_grid: np.ndarray,tile_transformations: list[list[str]]) -> np.ndarray | None:


        if not tile_transformations:
            return None

        row_length = len(tile_transformations[0])

        for layout_row in tile_transformations:
            if (len(layout_row) != row_length ):
                return None

        transformed_rows = []

        for layout_row in tile_transformations:
            transformed_row = []

            for transform_name in layout_row:
                transformed_row.append(self.apply_grid_transform(input_grid, transform_name))

            transformed_rows.append(transformed_row)

        tile_shape = transformed_rows[0][0].shape

        for transformed_row in transformed_rows:
            for tile in transformed_row:
                if tile.shape != tile_shape:
                    return None

        tiled_rows = []

        for transformed_row in transformed_rows:

            row_grid = np.concatenate(transformed_row,axis=1)
            tiled_rows.append(row_grid)

        output_grid = np.concatenate(tiled_rows,axis=0)



        return output_grid
    

    def get_divided_panels(self,input_grid: np.ndarray,regions: list[dict],relationships: list[dict]) -> dict | None:


        divider_relationships = [relationship
            for relationship in relationships
            if relationship["relationship"] == "divides_grid"]

        if not divider_relationships:
            background_color = self.get_background_color(input_grid)
            implied_panels = self.get_implied_panels(input_grid, background_color)

            if implied_panels is None:
                return None

            panels, orientation = implied_panels

            return {
                "panels": panels,
                "orientation": orientation,
                "divider_color": None,
                "background_color": background_color,
                "panel_count": 2,
                "panel_shape": panels[0].shape
            }

        orientations = {relationship["orientation"]
            for relationship in divider_relationships}

        if(len(orientations) != 1):
            return None

        orientation = next(iter(orientations))

        panels = [self.get_region_grid(input_grid, region)
            for region in regions]

        if len(panels) < 2:
            return None

        if any(panel.size == 0 for panel in panels):
            return None

        if any(panel.shape != panels[0].shape for panel in panels):
            return None

        background_color = self.get_background_color(input_grid)

        
        covered = np.zeros(input_grid.shape, dtype=bool)
        for region in regions:
            covered[region["parent_top"]:region["parent_bottom"] + 1, region["parent_left"]:region["parent_right"] + 1 ] = True

        divider_colors = {int(color) for color in input_grid[~covered]}
        divider_color = next(iter(divider_colors)) if len(divider_colors) == 1 else None

        return {
            "panels": panels,
            "orientation": orientation,
            "divider_color": divider_color,
            "background_color": background_color,
            "panel_count": len(panels),
            "panel_shape": panels[0].shape
        }

    def get_implied_panels(self, input_grid: np.ndarray, background_color: int):
        height, width = input_grid.shape

        candidates = []

        if (height % 2 == 0):
            middle = height // 2
            candidates.append(([input_grid[:middle, :],input_grid[middle:, :]],"horizontal"))

        if (width % 2 == 0):
            middle = width // 2
            candidates.append(([ input_grid[:, :middle],input_grid[:, middle:]], "vertical"))

        for panels, orientation in candidates:

            colors = [set(np.unique(panel)) - {background_color}for panel in panels]

            if (len(colors[0]) == 1 and len(colors[1]) == 1 and colors[0] != colors[1]):
                return panels, orientation

        return None
    

    def get_panel_orders(self, count: int) -> list[list[int]]:

        if count == 0:
            return [[]]

        all_permutations = []

        for first_index in range(count):
            remaining_indices = [index
                for index in range(count)
                if index != first_index]

            for rest in self.get_panel_orders(count - 1):
                
                all_permutations.append([first_index]
                    + [remaining_indices[position] for position in rest])


        return all_permutations



    def find_panel_combo_transformations(self,input_grid: np.ndarray,output_grid: np.ndarray,regions: list[dict],relationships: list[dict]) -> dict | None:


        panel_info = self.get_divided_panels(input_grid,regions,relationships)

        if panel_info is None:
            return None

        panels = panel_info["panels"]
        orientation = panel_info["orientation"]
        background_color = panel_info["background_color"]
        panel_count = panel_info["panel_count"]

        if( output_grid.shape != panels[0].shape):
            return None

        output_colors = []

        for color in np.unique(output_grid):
            if (int(color) != background_color):
                output_colors.append(int(color))

        valid_candidates = []

        for operation in ["and", "or", "xor", "nor", "nand", "xnor", "exact_overlap"]:
            for output_color in output_colors:
                predicted_output = self.apply_panel_combo(panels,background_color,operation,output_color=output_color,)

                if predicted_output is None:
                    continue

                if np.array_equal( predicted_output, output_grid):
                    
                    
                    valid_candidates.append({ "operation": operation,"output_color": output_color })


        for panel_order in self.get_panel_orders(panel_count):

            predicted_output = self.apply_panel_combo( panels,background_color,"ordered_overlay",panel_order=panel_order)

            if predicted_output is None:
                continue

            if np.array_equal(predicted_output,output_grid):
                
                valid_candidates.append({ "operation": "ordered_overlay", "panel_order": panel_order})

        if not valid_candidates:
            return None

        return {
            "change_type": "panel_combo",
            "orientation": orientation,
            "panel_count": panel_count,
            "valid_candidates": valid_candidates}



    def get_panel_candidate_key(self,candidate: dict) -> tuple:

        if (candidate["operation"] == "ordered_overlay"):
            
            return ( "ordered_overlay",tuple(candidate["panel_order"]))

        return (candidate["operation"],candidate["output_color"])

    

    def get_shared_panel_candidates(self,change: dict,other_training_candidates: list[list[dict]],color_change_keys: list[str]) -> list[dict]:

        shared_candidates = list(change["valid_candidates"])

        for candidates in other_training_candidates:
            matching_change = None

            for other in candidates:
                if self.changes_match(change, other, color_change_keys):
                    matching_change = other

                    break

            if matching_change is None:
                return []

            other_candidate_keys = []

            for candidate in matching_change["valid_candidates"]:

                other_candidate_keys.append(self.get_panel_candidate_key(candidate))

            surviving_candidates = []

            for candidate in shared_candidates:

                if self.get_panel_candidate_key(candidate) in other_candidate_keys:
                    surviving_candidates.append(candidate)

            shared_candidates = surviving_candidates

        return shared_candidates




    def apply_validated_panel_combo(self, input_grid: np.ndarray,regions: list[dict],relationships: list[dict],change: dict) -> np.ndarray | None:

        panel_info = self.get_divided_panels(input_grid,regions,relationships)

        if panel_info is None:
            return None

        if(panel_info["orientation"] != change["orientation"]):
            return None

        if(panel_info["panel_count"] != change["panel_count"]):
            return None

        panels = panel_info["panels"]
        background_color = panel_info["background_color"]

        predictions = []

        for candidate in change["valid_candidates"]:

            if (candidate["operation"] == "ordered_overlay"):

                prediction = self.apply_panel_combo(panels,background_color,"ordered_overlay",panel_order=candidate["panel_order"])
            else:

                prediction = self.apply_panel_combo(panels,background_color,candidate["operation"],output_color=candidate["output_color"])

            if prediction is not None:
                predictions.append(prediction)

        if not predictions:
            return None

        for prediction in predictions[1:]:
            if (prediction.shape != predictions[0].shape):
                return None

            if not np.array_equal(prediction,predictions[0]):

                return None


        return predictions[0]



    def apply_panel_combo(self, panels: list[np.ndarray],background_color: int,operation: str,output_color: int | None = None, panel_order: list[int] | None = None ) -> np.ndarray | None:

        if (len(panels) < 2):
            return None

        for panel in panels[1:]:

            if (panel.shape != panels[0].shape):
                return None

        if (operation == "ordered_overlay"):
            if panel_order is None:
                return None

            ordered_panels = []

            for panel_index in panel_order:
                ordered_panels.append(panels[panel_index])

            return self.apply_panel_order_overlay( ordered_panels, background_color)

        if operation not in ("xor", "or", "and", "nor", "nand", "xnor", "exact_overlap"):
            return None

        if output_color is None:
            return None

        occupied_count = np.zeros(panels[0].shape, dtype=int)

        for panel in panels:
            occupied_count += (panel != background_color).astype(int)

        or_mask = (occupied_count >= 1)
        and_mask = (occupied_count == len(panels))
        xor_mask = (occupied_count % 2 == 1)
        if (operation == "exact_overlap"):
            output_grid = panels[0].copy()
            for panel in panels[1:]:

                right_mask = panel != background_color
                left_mask = output_grid != background_color

                if np.any(right_mask & left_mask):
                    return panels[0].copy()
                output_grid[right_mask] = panel[right_mask]

            return output_grid
        elif (operation == "or"):
            final_mask = or_mask
        elif (operation == "and"):
            final_mask = and_mask
        elif (operation == "xor"):
            final_mask = xor_mask
        elif (operation == "nor"):
            final_mask = ~or_mask
        elif (operation == "nand"):
            final_mask = ~and_mask
        else:
            final_mask = ~xor_mask

        output_grid = np.full(panels[0].shape,background_color,dtype=panels[0].dtype)

        output_grid[final_mask] = output_color

        return output_grid



    def apply_panel_order_overlay( self, panels: list[np.ndarray],background_color: int) -> np.ndarray | None:

        if not panels:
            return None

        panel_shape = panels[0].shape

        for panel in panels[1:]:
            if (panel.shape != panel_shape):
                return None

        output_grid = np.full(panel_shape,background_color,dtype=panels[0].dtype)

        for panel in reversed(panels):

            non_background_mask = panel != background_color
            output_grid[non_background_mask] = panel[non_background_mask]

        return output_grid



    def cell_rule_table_is_valid(self,rule_table: dict ) -> bool:
        if not rule_table:
            return False

        for rule_candidates in rule_table.values():
            if (len(rule_candidates) == 0):
                return False

        return True

    

    def get_cell_hollow_state(self,shapes: list[Shape],row: int,column: int) -> int:
        
        for shape in shapes:

            if (row, column) in shape.cells:

                if shape.is_hollow:
                    return 1

                return 0

        return -1



    def get_ray_color(self,grid: np.ndarray,row: int,column: int,direction: str) -> int:
        
        
        row_step, column_step = DIRECTIONS[direction]

        height = grid.shape[0]
        width = grid.shape[1]

        current_row = row + row_step
        current_column = column + column_step

        while (0 <= current_row < height and 0 <= current_column < width):
            if (grid[current_row, current_column] != 0):
                return int(grid[current_row, current_column])

            current_row += row_step
            current_column += column_step

        return -1




    def get_fallback_cell_features(self,grid: np.ndarray,shapes: list[Shape],row: int,column: int) -> tuple:
       
       
        cross_features = self.get_cross_cell_features( grid,row,column)

        hollow_state = self.get_cell_hollow_state(shapes,row,column)

        left_ray_color = self.get_ray_color(grid,row,column,"left")

        right_ray_color = self.get_ray_color(grid,row,column,"right")


        return cross_features + (hollow_state, left_ray_color,right_ray_color)

    

    def learn_cell_rule_table(self,input_grid: np.ndarray,output_grid: np.ndarray, input_shapes: list[Shape]) -> dict:
        
        if (input_grid.shape != output_grid.shape):
            return {}

        rule_table = {}

        for row in range(input_grid.shape[0]):
            for column in range(input_grid.shape[1]):

                features = self.get_fallback_cell_features(input_grid,input_shapes,row,column)

                output_color = int(output_grid[row, column])

                rule_candidates = self.get_cell_rule_candidates(features,output_color)

                rule_key = self.get_cell_rule_key(features)

                if rule_key not in rule_table:

                    rule_table[rule_key] = set(rule_candidates)

                else:
                    rule_table[rule_key] = ( rule_table[rule_key] & set(rule_candidates))

        return rule_table



    def get_rule_table_examples( self, input_grid: np.ndarray,output_grid: np.ndarray,input_shapes: list[Shape]) -> dict:

        if (input_grid.shape != output_grid.shape):
            return {}

        rule_examples = {}

        for row in range(input_grid.shape[0]):
            for column in range(input_grid.shape[1]):
                features = self.get_fallback_cell_features(input_grid,input_shapes,row,column)

                output_color = int(output_grid[row, column])

                rule_candidates = self.get_cell_rule_candidates(features,output_color)

                rule_key = self.get_cell_rule_key(features)


                if rule_key not in rule_examples:
                    rule_examples[rule_key] = []

                rule_examples[rule_key].append({"position": (row, column),"output_color": output_color,"rule_candidates": rule_candidates})

        return rule_examples



    def get_background_color(self,grid: np.ndarray) -> int:


        colors, counts = np.unique(grid,return_counts=True )

        return int(colors[np.argmax(counts)])

    def get_target_axis(self, shape: Shape) -> str:

        cells = set(shape.cells)

        left_count = sum(1 for row, column in cells if column == shape.left)
        right_count = sum(1 for row, column in cells if column == shape.right)
        top_count = sum(1 for row, column in cells if row == shape.top)
        bottom_count = sum(1 for row, column in cells if row == shape.bottom)

        horizontal_score = left_count + right_count
        vertical_score = top_count + bottom_count

        if (horizontal_score > vertical_score):
            return "horizontal"

        if (vertical_score > horizontal_score):
            return "vertical"

        return None

    def get_reference_transformation(self, shape: Shape, info: dict) -> tuple[int, int, str]:

        axis = info["axis_position"]

        if (info["axis"] == "horizontal"):
            return 2 * axis - shape.bottom, shape.left, "flipped_v"

        return shape.top, 2 * axis - shape.right, "flipped_h"


    

    def get_paired_container_shapes(self,first: Shape,second: Shape, shapes: list[Shape]) -> list[Shape]:

        top = min(first.top, second.top)
        bottom = max(first.bottom, second.bottom)
        left = min(first.left, second.left)
        right = max(first.right, second.right)

        return self.get_shapes_in_bounds(top, bottom, left,right, shapes,{first.object_id, second.object_id})


    def get_shapes_in_bounds(self,top: int,bottom: int,left: int,right: int,shapes: list[Shape],
        excluded_ids: set[str] = set()) -> list[Shape]:

       
        enclosed = []

        for shape in shapes:

            if shape.object_id in excluded_ids:
                continue

            if (shape.top > top and shape.bottom < bottom and shape.left > left and shape.right < right ):
                enclosed.append(shape)

        return enclosed


    def get_enclosed_shapes(self, container: Shape, shapes: list[Shape]) -> list[Shape]:

        return self.get_shapes_in_bounds(container.top,container.bottom,container.left,
        container.right,shapes,{container.object_id})


    def get_direct_singleton_pairs(self,shapes: list[Shape]) -> list[tuple[Shape, Shape]]:
        singleton_shapes = []

        for shape in shapes:
            if( len(shape.cells) == 1):
                singleton_shapes.append(shape)

        pairs = []

        for first_index in range(len(singleton_shapes)):
            for second_index in range(first_index + 1,len(singleton_shapes)):

                first = singleton_shapes[first_index]
                second = singleton_shapes[second_index]

                if (first.color != second.color):
                    continue

                first_row, first_column = first.cells[0]
                second_row, second_column = second.cells[0]

                row_difference = abs(second_row - first_row)
                column_difference = abs(second_column - first_column)

                aligned = (row_difference == 0 or column_difference == 0 or row_difference == column_difference)

                if aligned:
                    pairs.append((first, second))

        return pairs

    def get_open_container_info(self, shape: Shape) -> dict | None:

        cells = set(shape.cells)

        top_full = all((shape.top, c) in cells for c in range(shape.left, shape.right + 1))
        bottom_full = all((shape.bottom, c) in cells for c in range(shape.left, shape.right + 1))
        left_full = all((r, shape.left) in cells for r in range(shape.top, shape.bottom + 1))
        right_full = all((r, shape.right) in cells for r in range(shape.top, shape.bottom + 1))

        if (top_full != bottom_full):
            solid_side = "top" if top_full else "bottom"

            return {"solid_side": solid_side,
                "axis": "horizontal",
                "axis_position": shape.top if top_full else shape.bottom}

        if (left_full != right_full):
            solid_side = "left" if left_full else "right"

            return {"solid_side": solid_side,
                "axis": "vertical",
                "axis_position": shape.left if left_full else shape.right}

        return None


    def get_container_reference(self, shape: Shape,first: Shape,first_info: dict,
        second: Shape, second_info: dict) -> tuple[Shape, dict]:

        if (first_info["axis"] == "horizontal"):
            first_distance = abs(shape.top - first_info["axis_position"])
            second_distance = abs(shape.bottom - second_info["axis_position"])
        else:
            first_distance = abs(shape.left - first_info["axis_position"])
            second_distance = abs(shape.right - second_info["axis_position"])

        if (first_distance <= second_distance):
            return first, first_info

        return second, second_info

    

    def get_container_pairs(self, shapes: list[Shape]) -> list[dict]:
        pairs = []

        for i, first in enumerate(shapes):
            first_info = self.get_open_container_info(first)

            if first_info is None:
                continue

            for second in shapes[i + 1:]:

                second_info = self.get_open_container_info(second)

                if second_info is None:
                    continue

                if (first.color != second.color):
                    continue

                if (first_info["axis"] != second_info["axis"]):
                    continue

                sides = {first_info["solid_side"], second_info["solid_side"]}

                if sides not in [{"top", "bottom"},{"left", "right"}]:
                    continue

                pairs.append({"first": first,
                    "first_info": first_info,
                    "second": second,
                    "second_info": second_info})

        return pairs


    def apply_shape_transformation_at_position( self,grid: np.ndarray,shape: Shape, transformation: str,
            new_top: int,new_left: int,preserve_source: bool = False) -> np.ndarray:

            output_grid = grid.copy()

            if not preserve_source:
                for row, column in shape.cells:
                    output_grid[row, column] = 0

            pattern = self.get_transformed_shape_pattern(shape,transformation)

            for row in range(pattern.shape[0]):
                for column in range(pattern.shape[1]):
                    if (pattern[row, column] == 0):
                        continue

                    output_grid[new_top + row,new_left + column] = shape.color

            return output_grid

    def apply_bent_endpoint_path(self, input_grid: np.ndarray, test_shapes: list[Shape], change: dict) -> np.ndarray:

        anchor_shape = None
        target_shape = None

        for shape in test_shapes:
            if(len(shape.cells) != 1):
                continue

            if (shape.color == change["anchor_color"]):
                anchor_shape = shape
            elif (shape.color == change["target_color"]):
                target_shape = shape

        if anchor_shape is None or target_shape is None:
            return input_grid.copy()

        return self.build_bent_endpoint_path(input_grid,anchor_shape.cells[0],target_shape.cells[0],change["path_color"],change["diagonal_steps"])


    def apply_direct_endpoint_path(self,input_grid: np.ndarray,test_shapes: list[Shape],change: dict) -> np.ndarray:
        output_grid = input_grid.copy()

        endpoint_shapes = []

        for shape in test_shapes:
            if (len(shape.cells) == 1 and shape.color == change["endpoint_color"]):
                endpoint_shapes.append(shape)

        pairs = self.get_direct_singleton_pairs(endpoint_shapes)

        for first, second in pairs:
            output_grid = self.build_direct_endpoint_path(output_grid,first.cells[0],second.cells[0],change["endpoint_color"],change["crossing_color"])

        return output_grid

    def apply_container_referenced_count(self,input_grid: np.ndarray, test_shapes: list[Shape],change: dict) -> np.ndarray:
        relationships = self.get_container_cell_relationships(input_grid,test_shapes)
        color_counts = self.get_container_referenced_color_counts(relationships)

        referenced_counts = color_counts[change["reference"]]

        if not referenced_counts:
            return input_grid.copy()

        color, count = referenced_counts[0]

        height = change["output_height"]
        width = change["output_width"]

        output_grid = np.zeros((height, width),dtype=int)

        positions = []

        if(change["start"] == "top"):

            if (change["direction"] == "right"):
                for row in range(height):
                    for column in range(width):
                        positions.append((row, column))
            elif (change["direction"] == "left"):
                for row in range(height):
                    for column in range(width - 1, -1, -1):
                        positions.append((row, column))
        elif (change["start"] == "bottom"):

            if (change["direction"] == "right"):
                for row in range(height - 1, -1, -1):
                    for column in range(width):
                        positions.append((row, column))
            elif (change["direction"] == "left"):
                for row in range(height - 1, -1, -1):
                    for column in range(width - 1, -1, -1):
                        positions.append((row, column))
        elif (change["start"] == "left"):
            if (change["direction"] == "down"):
                for column in range(width):
                    for row in range(height):
                        positions.append((row, column))

            elif (change["direction"] == "up"):
                for column in range(width):
                    for row in range(height - 1, -1, -1):
                        positions.append((row, column))
        elif (change["start"] == "right"):

            if (change["direction"] == "down"):
                for column in range(width - 1, -1, -1):
                    for row in range(height):
                        positions.append((row, column))
            elif (change["direction"] == "up"):
                for column in range(width - 1, -1, -1):
                    for row in range(height - 1, -1, -1):
                        positions.append((row, column))

        for index in range(count):
            if (index >= len(positions)):
                break

            row, column = positions[index]
            output_grid[row, column] = color

        return output_grid


   
    def get_transformed_shape_pattern(self, shape: Shape, transformation: str ) -> np.ndarray:
        return self.apply_grid_transform(shape.pattern, transformation)

    

    def get_transformed_shape_position(self,shape: Shape,container: Shape,transformation: str) -> tuple[int, int]:
        if (transformation == "same"):
            return shape.top, shape.left

        if (transformation == "flipped_h"):
            new_top = shape.top
            new_left = container.left + container.right - shape.right
            return new_top, new_left

        if (transformation == "flipped_v"):
            new_top = container.top + container.bottom - shape.bottom
            new_left = shape.left
            return new_top, new_left

        if (transformation == "rotation_180"):
            new_top = container.top + container.bottom - shape.bottom
            new_left = container.left + container.right - shape.right
            return new_top, new_left

        return shape.top, shape.left


    def apply_shape_transformation( self,input_grid: np.ndarray, shape: Shape,container: Shape,transformation: str, preserve_source: bool = True) -> np.ndarray:

        output_grid = input_grid.copy()

        if not preserve_source:
            for row, column in shape.cells:
                output_grid[row, column] = 0

        transformed_pattern = self.get_transformed_shape_pattern(shape,transformation)

        new_top, new_left = self.get_transformed_shape_position(shape,container,transformation)

        for row in range(transformed_pattern.shape[0]):
            for column in range(transformed_pattern.shape[1]):

                if (transformed_pattern[row, column] == 0):
                    continue

                target_row = new_top + row
                target_column = new_left + column

                if (0 <= target_row < output_grid.shape[0] and 0 <= target_column < output_grid.shape[1]):
                    output_grid[target_row,target_column] = shape.color

        return output_grid


    # def find_container_count_transformations(self,input_grid: np.ndarray,input_shapes: list[Shape],output_grid: np.ndarray,
    #     output_shapes: list[Shape] ) -> list[dict]:

    #     transformations = []

    #     relationships = self.get_container_cell_relationships(input_grid,input_shapes)
    #     color_counts = self.get_container_referenced_color_counts(relationships)

    #     if (len(output_shapes) != 1):
    #         return transformations

    #     output_shape = output_shapes[0]
    #     output_color = output_shape.color
    #     output_count = len(output_shape.cells)

    #     for reference in ("inside", "outside"):
    #         for color, count in color_counts[reference]:
    #             if (color == output_color and count == output_count):

    #                 transformations.append({
    #                     "transformation_type": "grid",
    #                     "transformation": "container_referenced_count",
    #                     "reference": reference,
    #                     "output_height": output_grid.shape[0],
    #                     "output_width": output_grid.shape[1]
    #                 })

    #     return transformations
    def find_container_count_transformations(
        self,
        input_grid: np.ndarray,
        input_shapes: list[Shape],
        output_grid: np.ndarray,
        output_shapes: list[Shape]
    ) -> list[dict]:

        transformations = []

        relationships = self.get_container_cell_relationships(
            input_grid,
            input_shapes
        )

        color_counts = self.get_container_referenced_color_counts(
            relationships
        )

        if len(output_shapes) != 1:
            return transformations

        output_shape = output_shapes[0]
        output_color = output_shape.color
        output_count = len(output_shape.cells)

        height = output_grid.shape[0]
        width = output_grid.shape[1]

        for reference in ("inside", "outside"):

            for color, count in color_counts[reference]:

                if color != output_color:
                    continue

                if count != output_count:
                    continue

                for start, directions in (
                    ("top", ("right", "left")),
                    ("bottom", ("right", "left")),
                    ("left", ("down", "up")),
                    ("right", ("down", "up"))
                ):

                    for direction in directions:

                        positions = []

                        if start == "top":

                            if direction == "right":
                                for row in range(height):
                                    for column in range(width):
                                        positions.append((row, column))

                            elif direction == "left":
                                for row in range(height):
                                    for column in range(width - 1, -1, -1):
                                        positions.append((row, column))

                        elif start == "bottom":

                            if direction == "right":
                                for row in range(height - 1, -1, -1):
                                    for column in range(width):
                                        positions.append((row, column))

                            elif direction == "left":
                                for row in range(height - 1, -1, -1):
                                    for column in range(width - 1, -1, -1):
                                        positions.append((row, column))

                        elif start == "left":

                            if direction == "down":
                                for column in range(width):
                                    for row in range(height):
                                        positions.append((row, column))

                            elif direction == "up":
                                for column in range(width):
                                    for row in range(height - 1, -1, -1):
                                        positions.append((row, column))

                        elif start == "right":

                            if direction == "down":
                                for column in range(width - 1, -1, -1):
                                    for row in range(height):
                                        positions.append((row, column))

                            elif direction == "up":
                                for column in range(width - 1, -1, -1):
                                    for row in range(height - 1, -1, -1):
                                        positions.append((row, column))

                        predicted_grid = np.zeros(
                            (height, width),
                            dtype=int
                        )

                        for index in range(count):

                            if index >= len(positions):
                                break

                            row, column = positions[index]
                            predicted_grid[row, column] = color

                        if np.array_equal(
                            predicted_grid,
                            output_grid
                        ):

                            transformations.append({
                                "transformation_type": "grid",
                                "transformation":
                                    "container_referenced_count",
                                "reference": reference,
                                "output_height": height,
                                "output_width": width,
                                "start": start,
                                "direction": direction
                            })

        return transformations
    

    def get_container_cell_relationships(self,grid: np.ndarray,shapes: list[Shape]) -> list[dict]:
        relationships = []

        for container in shapes:

            if not container.is_hollow:
                continue

            enclosed_shapes = self.get_enclosed_shapes( container,shapes)

            enclosed_cell_positions = set()

            for enclosed_shape in enclosed_shapes:
                for row, column in enclosed_shape.cells:
                    enclosed_cell_positions.add( (row, column))

            for shape in shapes:
                if (shape.object_id == container.object_id):
                    continue

                for row, column in shape.cells:

                    if (row, column) in enclosed_cell_positions:
                        relationship_degree = "inside"
                    else:
                        relationship_degree = "outside"

                    relationships.append({
                        "source_item": "cell",
                        "source_position": (row, column),
                        "source_color": shape.color,
                        "relationship_type": "containment",
                        "relationship_degree": relationship_degree,
                        "target_item": "object",
                        "target_id": container.object_id
                    })

        return relationships


    def get_container_referenced_color_counts( self,relationships: list[dict]) -> dict[str, list[tuple[int, int]]]:
        inside_counts = {}
        outside_counts = {}

        for relationship in relationships:

            if (relationship["relationship_type"] != "containment"):
                continue

            color = relationship["source_color"]
            degree = relationship["relationship_degree"]

            if(degree == "inside"):

                if color not in inside_counts:
                    inside_counts[color] = 0

                inside_counts[color] += 1
            elif (degree == "outside"):

                if color not in outside_counts:
                    outside_counts[color] = 0

                outside_counts[color] += 1

        inside = []

        for color, count in inside_counts.items():
            inside.append((color, count))

        outside = []

        for color, count in outside_counts.items():
            outside.append((color, count))

        inside.sort(key=lambda item: item[1],reverse=True)
        outside.sort(key=lambda item: item[1],reverse=True)

        return {"inside": inside,"outside": outside}

    
    
    def get_enclosed_shape_operations(self, shapes: list[Shape], transformation_source: str) -> list[dict]:

        operations = []

        if (transformation_source == "container_axis"):
            for container in shapes:
                if not container.is_hollow:
                    continue

                axis = self.get_target_axis(container)

                if (axis == "vertical"):
                    transformation = "flipped_h"
                elif(axis == "horizontal"):
                    transformation = "flipped_v"
                else:
                    continue

                for shape in self.get_enclosed_shapes(container, shapes):

                    new_top, new_left = self.get_transformed_shape_position(shape,container,transformation)

                    operations.append({
                        "shape": shape,
                        "transformation": transformation,
                        "new_top": new_top,
                        "new_left": new_left
                    })


        elif (transformation_source == "paired_container_axis"):
            for pair in self.get_container_pairs(shapes):
                first = pair["first"]
                first_info = pair["first_info"]
                second = pair["second"]
                second_info = pair["second_info"]

                contained_shapes = self.get_paired_container_shapes(first, second, shapes)

                for shape in contained_shapes:


                    container, info = self.get_container_reference(shape,first,first_info,second,second_info)

                    new_top, new_left, transformation = (self.get_reference_transformation(shape,info))

                    operations.append({
                        "shape": shape,
                        "transformation": transformation,
                        "new_top": new_top,
                        "new_left": new_left
                    })

        return operations

    def find_enclosed_shape_transformations( self, input_grid: np.ndarray, output_grid: np.ndarray,input_shapes: list[Shape]) -> list[dict]:

        transformations = []
        transformation_sources = [("container_axis", True),("paired_container_axis", False)]

        for transformation_source, preserve_source in transformation_sources:

            operations = self.get_enclosed_shape_operations(input_shapes,transformation_source )

            if not operations:
                continue

            predicted_grid = input_grid.copy()

            for operation in operations:
                predicted_grid = self.apply_shape_transformation_at_position(predicted_grid,operation["shape"],
                    operation["transformation"],operation["new_top"],operation["new_left"],
                    preserve_source=preserve_source)

            if np.array_equal(predicted_grid, output_grid):
                transformations.append({
                    "transformation_type": "object",
                    "transformation": "transform_enclosed_shapes",
                    "transformation_source": transformation_source,
                    "preserve_source": preserve_source
                })


        return transformations
    
    def is_hollow(self, grid: np.ndarray, shape: Shape) -> bool:
        hollow_regions = self.get_hollow_regions(grid, shape)
        return len(hollow_regions) > 0


    def get_hollow_regions( self,grid: np.ndarray,shape: Shape) -> list[list[tuple[int, int]]]:

            hollow_regions = []
            visited = set()
            background_color = self.get_background_color(grid)

            top = shape.top
            bottom = shape.bottom
            left = shape.left
            right = shape.right

            shape_cells = set(shape.cells)

            directions = [(-1, 0),(1, 0),(0, -1),(0, 1)]

            for row in range(top, bottom + 1):
                for column in range(left, right + 1):

                    if (row, column) in shape_cells:
                        continue

                    if (row, column) in visited:
                        continue

                    if grid[row, column] != background_color:
                        continue

                    region = []
                    region_stack = [(row, column)]
                    touches_boundary = False

                    while region_stack:

                        current_row, current_column = region_stack.pop()

                        if (current_row, current_column) in visited:
                            continue

                        visited.add((current_row, current_column) )

                        region.append( (current_row, current_column))

                        if (current_row == top or current_row == bottom or current_column == left or current_column == right):
                            touches_boundary = True

                        for row_step, column_step in directions:

                            next_row = current_row + row_step
                            next_column = current_column + column_step

                            if (next_row < top or next_row > bottom or next_column < left or next_column > right):
                                continue

                            if ( next_row,next_column) in visited:
                                continue

                            if (next_row,next_column) in shape_cells:
                                continue

                            if (grid[next_row, next_column] != background_color):
                                continue

                            region_stack.append((next_row, next_column))

                    if not touches_boundary:
                        hollow_regions.append(region)

            return hollow_regions
    


    def get_shape_boundaries(self, cells: list[tuple[int, int]]) -> dict:
        rows =  [cell[0] for cell in cells]
        columns = [cell[1] for cell in cells]

        top = min(rows)
        bottom = max(rows)
        left = min(columns)
        right = max(columns)
        height = bottom-top+1
        width = right-left+1

        return{"top": top, "bottom":bottom, "left": left, "right": right, "height": height, "width": width}



    def analyze_grid(self, grid: np.ndarray, grid_id: str, grid_type: str = "full", parent_id = None, parent_top = None,
            parent_bottom = None, parent_left = None, parent_right = None) -> dict:
        
        colors, counts = np.unique(grid, return_counts=True)

        colors_list = colors.tolist()
        counts_list = counts.tolist()

        color_counts= dict(zip(colors_list, counts_list))

        full_rows = []
        full_columns = []

        for row in range(grid.shape[0]):
            current_row = grid[row]

            if np.all(current_row == current_row[0]):
                full_rows.append({"index": row, "color": current_row[0].item()})

        for column in range(grid.shape[1]):
            current_column = grid[:, column]

            if np.all(current_column == current_column[0]):
                full_columns.append({"index": column, "color": current_column[0].item(),})

        corners = {
            "top_left": grid[0, 0].item(),
            "top_right": grid[0, -1].item(),
            "bottom_left": grid[-1, 0].item(),
            "bottom_right": grid[-1, -1].item()
        }

        edges = {
            "top": grid[0, :].tolist(),
            "bottom": grid[-1, :].tolist(),
            "left": grid[:, 0].tolist(),
            "right": grid[:, -1].tolist()
        }

        return {
            "grid_id": grid_id,
            "grid_type": grid_type,
            "parent_id": parent_id,
            "parent_top": parent_top,
            "parent_bottom": parent_bottom,
            "parent_left": parent_left,
            "parent_right": parent_right,
            "height": grid.shape[0],
            "width": grid.shape[1],
            "colors": set(int(color) for color in colors),
            "color_counts": color_counts,
            "is_solid": len(colors) == 1,
            "full_rows": full_rows,
            "full_columns": full_columns,
            "corners": corners,
            "edges": edges
        }

    def get_color_frequency_order(self,  grid: np.ndarray, ascending: bool = False) -> list[tuple[int, int]]:
        color_counts = []

        for color in np.unique(grid):
            if (color == 0):
                continue

            count = int(np.sum(grid == color))
            color_counts.append((int(color), count))

            color_counts.sort(key=lambda item: item[1], reverse=True)

        return color_counts


    def get_object_color_frequency_order(self, input_shapes: list[Shape],  exclude_source: str) -> list[tuple[int, int]]:

        if not input_shapes:
            return []

        if (exclude_source == "grid_color"):
            largest_shape = self.get_shape_by_reference(input_shapes, "largest")

            if largest_shape is None:
                return []

            excluded_color = largest_shape.color
        elif(exclude_source == "highest_object_count"):
            excluded_color = self.get_most_frequent_object_color(input_shapes)

            if excluded_color is None:
                return []
        else:
            return []

        color_counts = {}

        for shape in input_shapes:
            if (shape.color == excluded_color):
                continue

            if shape.color not in color_counts:
                color_counts[shape.color] = 0

            color_counts[shape.color] += 1

        color_order = []

        for color, count in color_counts.items():
            color_order.append((color, count))

        color_order.sort(key=lambda item: item[1])

        return color_order


    def get_most_frequent_object_color(self, input_shapes: list[Shape]) -> int | None:

        if not input_shapes:
            return None

        largest_shape = self.get_shape_by_reference(input_shapes,"largest")

        color_counts = {}

        for shape in input_shapes:

            if largest_shape is not None and shape.id == largest_shape.id:
                continue

            if shape.color not in color_counts:
                color_counts[shape.color] = 0

            color_counts[shape.color] += 1

        if not color_counts:
            return None

        return max(color_counts, key=color_counts.get)


    def build_color_frequency_grid(self,color_order: list[tuple[int, int]], start: str = "left", direction: str = "down") -> np.ndarray:

        if not color_order:
            return np.array([[]], dtype=int)

        max_count = max(count for color, count in color_order)
        color_count = len(color_order)

        if (start in ("left", "right")):
            height = max_count
            width = color_count


            output_grid = np.zeros((height, width), dtype=int)

            for index, (color, count) in enumerate(color_order):

                if (start == "left"):
                    column = index
                else:
                    column = width - 1 - index


                if (direction == "down"):
                    for row in range(count):
                        output_grid[row, column] = color
                elif (direction == "up"):
                    for row in range(height - count, height):
                        output_grid[row, column] = color

        elif (start in ("top", "bottom")):

            height = color_count
            width = max_count

            output_grid = np.zeros((height, width), dtype=int)

            for index, (color, count) in enumerate(color_order):

                if (start == "top"):
                    row = index
                else:
                    row = height - 1 - index


                if (direction == "right"):
                    for column in range(count):
                        output_grid[row, column] = color
                elif (direction == "left"):
                    for column in range(width - count, width):
                        output_grid[row, column] = color

        else:
            return np.array([[]], dtype=int)

        return output_grid


    def find_color_frequency_transformations(self,input_grid: np.ndarray,output_grid: np.ndarray) -> list[dict]:
        transformations = []

        color_order = self.get_color_frequency_order(input_grid)

        for start, directions in (
            ("left", ("down", "up")),
            ("right", ("down", "up")),
            ("top", ("right", "left")),
            ("bottom", ("right", "left"))):

            for direction in directions:

                predicted_grid = self.build_color_frequency_grid(color_order,start,direction)

                if np.array_equal(predicted_grid, output_grid):
                    transformations.append({
                        "transformation_type": "grid",
                        "transformation": "color_frequency",
                        "start": start,
                        "direction": direction
                    })

        return transformations


    def find_bent_endpoint_path_transformations(self,input_grid: np.ndarray,  output_grid: np.ndarray, input_shapes: list[Shape] ) -> list[dict]:
        transformations = []

        if (input_grid.shape != output_grid.shape):
            return transformations



        endpoint_shapes = []

        for shape in input_shapes:
            if (len(shape.cells) == 1):
                endpoint_shapes.append(shape)

        if (len(endpoint_shapes) != 2):
            return transformations

        changed_cells = input_grid != output_grid

        if not np.any(changed_cells):
            return transformations

        if np.any(input_grid[changed_cells] != 0):
            return transformations

        path_colors = np.unique(output_grid[changed_cells])



        if (len(path_colors) != 1):
            return transformations


        path_color = int(path_colors[0])

        for anchor in endpoint_shapes:

            if (anchor.object_id == endpoint_shapes[0].object_id):
                target = endpoint_shapes[1]
            else:
                target = endpoint_shapes[0]

            anchor_row, anchor_column = anchor.cells[0]
            target_row, target_column = target.cells[0]

            row_distance = abs(target_row - anchor_row)
            column_distance = abs(target_column - anchor_column)

            max_diagonal_steps = min(row_distance,column_distance )

            for diagonal_steps in range(max_diagonal_steps + 1):

                predicted_grid = self.build_bent_endpoint_path(input_grid,anchor.cells[0],target.cells[0], path_color,diagonal_steps)

                if np.array_equal( predicted_grid, output_grid):

                    transformations.append({
                        "transformation_type": "grid",
                        "transformation": "bent_endpoint_path",
                        "anchor_color": anchor.color,
                        "target_color": target.color,
                        "path_color": path_color,
                        "diagonal_steps": diagonal_steps
                    })

        return transformations

    

    def find_object_color_frequency_transformations( self, input_shapes: list[Shape], output_grid: np.ndarray ) -> list[dict]:
        transformations = []

        for exclude_source in ("grid_color", "highest_object_count"):

            color_order = self.get_object_color_frequency_order(input_shapes, exclude_source)

            if not color_order:
                return transformations

            for start, directions in (
                ("left", ("down", "up")),
                ("right", ("down", "up")),
                ("top", ("right", "left")),
                ("bottom", ("right", "left"))
            ):

                for direction in directions:

                    predicted_grid = self.build_color_frequency_grid(color_order, start, direction )

                    if np.array_equal(predicted_grid,output_grid):

                        transformations.append({
                            "transformation_type": "grid",
                            "transformation": "object_color_frequency",
                            "start": start,
                            "exclude_source": exclude_source,
                            "direction": direction
                        })

        return transformations

    def get_single_bar_info(self, grid: np.ndarray) -> dict | None:
        
        if (grid.shape[0] == 1):
            values = grid[0]
            orientation = "horizontal"
            anchor_start = "left"
            anchor_end = "right"
        elif (grid.shape[1] == 1):
            values = grid[:, 0]
            orientation = "vertical"
            anchor_start = "top"
            anchor_end = "bottom"
        else:
            return None


        nonzero = np.where(values != 0)[0]

        if (len(nonzero) == 0):
            return None

        start = int(nonzero[0])
        end = int(nonzero[-1])
        color = int(values[start])

        if not np.all(values[start:end + 1] == color):
            return None

        if (start == 0):
            anchor = anchor_start
        elif(end == len(values) - 1):
            anchor = anchor_end
        else:
            anchor = "middle"

        return {
            "color": color,
            "orientation": orientation,
            "length": end - start + 1,
            "start": start,
            "end": end,
            "anchor": anchor,
            "grid_length": len(values)}

    def build_progressive_bar_grid(self,bar_info: dict,sequence_count: int,sequence_start: str,length_change: int) -> np.ndarray:

        color = bar_info["color"]
        orientation = bar_info["orientation"]
        anchor = bar_info["anchor"]
        start_length = bar_info["length"]

        if (orientation == "horizontal"):
            width = bar_info["grid_length"]
            output_grid = np.zeros((sequence_count, width), dtype=int)

            for step in range(sequence_count):

                length = start_length + step * length_change
                length = max(0, min(length, width))

                if (sequence_start == "top"):
                    row = step
                else:
                    row = sequence_count - 1 - step

                if (anchor == "left"):
                    output_grid[row, :length] = color
                elif (anchor == "right"):
                    output_grid[row, width - length:] = color
        else:

            height = bar_info["grid_length"]
            output_grid = np.zeros((height, sequence_count), dtype=int)

            for step in range(sequence_count):

                length = start_length + step * length_change
                length = max(0, min(length, height))

                if (sequence_start == "left"):
                    column = step
                else:
                    column = sequence_count - 1 - step

                if (anchor == "top"):
                    output_grid[:length, column] = color

                elif (anchor == "bottom"):
                    output_grid[height - length:, column] = color

        return output_grid


    def build_bent_endpoint_path(self,input_grid: np.ndarray, anchor_position: tuple[int, int],target_position: tuple[int, int],
        path_color: int, diagonal_steps: int) -> np.ndarray:

        output_grid = input_grid.copy()

        current_row, current_column = anchor_position
        target_row, target_column = target_position

        for steps in range(diagonal_steps):

            row_difference = target_row - current_row
            column_difference = target_column - current_column

            if (abs(row_difference) <= 1 or abs(column_difference) <= 1):
                break

            if (row_difference > 0):
                current_row += 1
            else:
                current_row -= 1

            if (column_difference > 0):
                current_column += 1
            else:
                current_column -= 1

            output_grid[current_row,current_column] = path_color

        while True:

            row_difference = target_row - current_row
            column_difference = target_column - current_column

            row_distance = abs(row_difference)
            column_distance = abs(column_difference)

            if (row_distance == column_distance):
                break

            if (row_distance > column_distance):
                if (row_difference > 0):
                    current_row += 1
                else:
                    current_row -= 1
            else:
                if (column_difference > 0):
                    current_column += 1
                else:
                    current_column -= 1

            output_grid[current_row,current_column] = path_color


        while True:

            row_difference = target_row - current_row
            column_difference = target_column - current_column

            if (abs(row_difference) <= 1 and abs(column_difference) <= 1 ):
                break

            if (row_difference > 0):
                current_row += 1
            elif (row_difference < 0):
                current_row -= 1

            if (column_difference > 0):
                current_column += 1
            elif (column_difference < 0):
                current_column -= 1

            output_grid[current_row,current_column] = path_color

        return output_grid


    def build_direct_endpoint_path(self,input_grid: np.ndarray,first_position: tuple[int, int],second_position: tuple[int, int],
        line_color: int,crossing_color: int) -> np.ndarray:

        output_grid = input_grid.copy()

        first_row, first_column = first_position
        second_row, second_column = second_position

        row_difference = second_row - first_row
        column_difference = second_column - first_column

        if (row_difference == 0):
            row_step = 0
            column_step = 1 if column_difference > 0 else -1
        elif( column_difference == 0):
            row_step = 1 if row_difference > 0 else -1
            column_step = 0
        elif (abs(row_difference) == abs(column_difference)):
            row_step = 1 if row_difference > 0 else -1
            column_step = 1 if column_difference > 0 else -1
        else:
            return output_grid

        current_row = first_row + row_step
        current_column = first_column + column_step

        while ((current_row,current_column) != (second_row,second_column)):
            if (input_grid[current_row, current_column] == 0):
                output_grid[current_row, current_column] = line_color
            else:
                output_grid[current_row, current_column] = crossing_color

            current_row += row_step
            current_column += column_step

        return output_grid


    def find_progressive_bar_transformations(self,input_grid: np.ndarray, output_grid: np.ndarray) -> list[dict]:
        transformations = []

        bar_info = self.get_single_bar_info(input_grid)

        if bar_info is None:
            return transformations


        if (bar_info["orientation"] == "horizontal"):
            sequence_starts = ("top", "bottom")
            sequence_count = output_grid.shape[0]
        else:
            sequence_starts = ("left", "right")
            sequence_count = output_grid.shape[1]

        for divisor in range(1, bar_info["grid_length"] + 1):

            if (bar_info["grid_length"] // divisor != sequence_count):
                continue

            for sequence_start in sequence_starts:

                for length_change in (-2, -1, 1, 2):

                    predicted_grid = self.build_progressive_bar_grid(bar_info,sequence_count,sequence_start,length_change)

                    if np.array_equal(predicted_grid, output_grid):

                        transformations.append({
                            "transformation_type": "grid",
                            "transformation": "progressive_bar",
                            "orientation": bar_info["orientation"],
                            "anchor": bar_info["anchor"],
                            "sequence_start": sequence_start,
                            "length_change": length_change,
                            "divisor": divisor
                        })

        return transformations


    def find_direct_endpoint_path_transformations(self,input_grid: np.ndarray,output_grid: np.ndarray,input_shapes: list[Shape]) -> list[dict]:
        transformations = []

        if (input_grid.shape != output_grid.shape):
            return transformations

        pairs = self.get_direct_singleton_pairs(input_shapes)

        if not pairs:
            return transformations

        changed_cells = (input_grid != output_grid)
        crossing_colors = set()

        for row, column in np.argwhere(changed_cells):
            input_color = int(input_grid[row, column])
            output_color = int(output_grid[row, column])

            if (input_color != 0 and output_color != input_color):
                crossing_colors.add(output_color)

        if (len(crossing_colors) != 1):
            return transformations

        crossing_color = next(iter(crossing_colors))

        for first, second in pairs:
            predicted_grid = self.build_direct_endpoint_path(input_grid,first.cells[0],second.cells[0],first.color,crossing_color)

            if not np.array_equal( predicted_grid,output_grid):
                continue

            transformations.append({
                "transformation_type": "grid",
                "transformation": "direct_endpoint_path",
                "endpoint_color": first.color,
                "crossing_color": crossing_color
            })

        return transformations