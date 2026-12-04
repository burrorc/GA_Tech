import numpy as np


DEBUG_TOPICS = {
    "training_header",
    # "input_grid",
    # "output_grid",
    # "input_shapes",
    # "output_shapes",
    "change_candidates",
    "validated_changes",
    # "grid_rotation_flip_transformations",

    # "endpoint_path_transformations",
    # "endpoint_path_candidates",

    # "direct_endpoint_path",
    # "direct_endpoint_pairs",
    # "direct_endpoint_path_transformations",
    # "direct_endpoint_path_candidates",

    # "single_bar",
    # "progressive_bar",

    # "color_frequency_order",
    # "color_frequency_transformations",
    # "object_color_frequency_order",
    # "object_color_frequency_transformations",

    # "hollow_containers",
    # "container_color_counts",
    # "container_cell_relationships",
    # "container_count_transformations",
    # "container_pairs",

    # "shape_cell_coverage",

    # "color_mappings",
    # "color_key_mappings",

    # "region_quad_completions",
    # "input_regions",

    # "enclosed_shape_transformations",
    # "enclosed_shape_candidates",

    # "object_slots",
    # "slot_matches",
    # "slot_move_match",
    # "slot_move_transformations",
    # "fit_slot_candidates",
}


class ArcDebugger:
    def __init__(self, agent, output_file: str = "debug_output.txt") -> None:
        self.agent = agent
        self.debug_topics = set(DEBUG_TOPICS)
        self.output_file = output_file

        with open(self.output_file, "w") as debug_file:
            pass

    def __getattr__(self, name):
        return getattr(self.agent, name)

    def debug_enabled(self, topic: str) -> bool:
    
            return topic in self.debug_topics

    def debug_print(self, topic: str, *values, file=None) -> None:
    
            if not self.debug_enabled(topic):
                return
    
            print(*values, file=file)

    def debug_training_analysis(
            self,
            analysis: ProblemAnalysis,
            change_candidates: list[dict],
            training_set: int
        ) -> None:
    
            if not self.debug_topics:
                return
    
            with open(self.output_file, "a") as debug_file:
    
                self.debug_training_header(
                    training_set,
                    debug_file
                )
    
                self.debug_training_grids(
                    analysis,
                    debug_file
                )

                if self.debug_enabled("change_candidates"):

                    print(
                        "\nCHANGE CANDIDATES:",
                        file=debug_file
                    )

                    for candidate in change_candidates:
                        print(
                            candidate,
                            file=debug_file
                        )
    
                self.debug_bar_analysis(
                    analysis,
                    debug_file
                )
    
                self.debug_color_frequency_analysis(
                    analysis,
                    debug_file
                )
    
                self.debug_container_analysis(
                    analysis,
                    debug_file
                )
    
                self.debug_shape_analysis(
                    analysis,
                    debug_file
                )
    
                self.debug_container_pair_analysis(
                    analysis,
                    debug_file
                )
    
                self.debug_mapping_analysis(
                    analysis,
                    debug_file
                )
    
                self.debug_region_analysis(
                    analysis,
                    debug_file
                )
    
                self.debug_enclosed_shape_analysis(
                    analysis,
                    change_candidates,
                    debug_file
                )
    
                self.debug_slot_analysis(
                    analysis,
                    change_candidates,
                    debug_file
                )
    
                if self.debug_enabled("endpoint_path_candidates"):
    
                    print(
                        "\nENDPOINT PATH CHANGE CANDIDATES:",
                        file=debug_file
                    )
    
                    for candidate in change_candidates:
    
                        if candidate.get("change_type") == "bent_endpoint_path":
    
                            print(
                                candidate,
                                file=debug_file
                            )
    
                if self.debug_enabled("direct_endpoint_path"):
    
                    print(
                        "\nDIRECT ENDPOINT PATH SEARCH:",
                        file=debug_file
                    )
    
                    pairs = self.get_direct_singleton_pairs(
                        analysis.input_shapes
                    )
    
                    changed_cells = (
                        analysis.input_grid
                        != analysis.output_grid
                    )
    
                    crossing_colors = set()
    
                    for row, column in np.argwhere(changed_cells):
    
                        input_color = int(
                            analysis.input_grid[row, column]
                        )
    
                        output_color = int(
                            analysis.output_grid[row, column]
                        )
    
                        if (
                            input_color != 0
                            and output_color != input_color
                        ):
                            crossing_colors.add(
                                output_color
                            )
    
                    print(
                        "crossing colors:",
                        crossing_colors,
                        file=debug_file
                    )
    
                    if len(crossing_colors) == 1:
    
                        crossing_color = next(
                            iter(crossing_colors)
                        )
    
                        for first, second in pairs:
    
                            predicted_grid = self.build_direct_endpoint_path(
                                analysis.input_grid,
                                first.cells[0],
                                second.cells[0],
                                first.color,
                                crossing_color
                            )
    
                            if np.array_equal(
                                predicted_grid,
                                analysis.output_grid
                            ):
    
                                print(
                                    "MATCH:",
                                    "endpoint color:",
                                    first.color,
                                    "first:",
                                    first.cells[0],
                                    "second:",
                                    second.cells[0],
                                    "crossing color:",
                                    crossing_color,
                                    file=debug_file
                                )
    
    
                if self.debug_enabled("direct_endpoint_pairs"):
    
                    print(
                        "\nDIRECT SINGLETON PAIRS:",
                        file=debug_file
                    )
    
                    for first, second in self.get_direct_singleton_pairs(
                        analysis.input_shapes
                    ):
    
                        print(
                            "color:",
                            first.color,
                            "first:",
                            first.cells[0],
                            "second:",
                            second.cells[0],
                            file=debug_file
                        )
    
                if self.debug_enabled(
                    "direct_endpoint_path_transformations"
                ):
    
                    transformations = (
                        self.find_direct_endpoint_path_transformations(
                            analysis.input_grid,
                            analysis.output_grid,
                            analysis.input_shapes
                        )
                    )
    
                    print(
                        "\nDIRECT ENDPOINT PATH TRANSFORMATIONS:",
                        file=debug_file
                    )
    
                    for transformation in transformations:
    
                        print(
                            transformation,
                            file=debug_file
                        )
                if self.debug_enabled("direct_endpoint_path_candidates"):
    
                    print(
                        "\nDIRECT ENDPOINT PATH CHANGE CANDIDATES:",
                        file=debug_file
                    )
    
                    for candidate in change_candidates:
    
                        if candidate.get("change_type") == "direct_endpoint_path":
                            print(
                                candidate,
                                file=debug_file
                            )

    def debug_training_header(
            self,
            training_set: int,
            debug_file
        ) -> None:
    
            if not self.debug_enabled("training_header"):
                return
    
            print("\n==============================", file=debug_file)
            print(f"TRAINING SET {training_set}", file=debug_file)
            print("==============================", file=debug_file)

    def debug_training_grids(
            self,
            analysis: ProblemAnalysis,
            debug_file
        ) -> None:
    
            if self.debug_enabled("input_grid"):
                print("\nINPUT GRID:", file=debug_file)
                print(analysis.input_grid, file=debug_file)
    
            if self.debug_enabled("output_grid"):
                print("\nOUTPUT GRID:", file=debug_file)
                print(analysis.output_grid, file=debug_file)



            if self.debug_enabled(
                "grid_rotation_flip_transformations"
            ):

                print(
                    "\nGRID ROTATION/FLIP TRANSFORMATIONS:",
                    self.find_grid_rotation_flip_transformations(
                        analysis.input_grid,
                        analysis.output_grid
                    ),
                    file=debug_file
                )

                print(
                    "SAME:",
                    np.array_equal(
                        analysis.input_grid,
                        analysis.output_grid
                    ),
                    file=debug_file
                )

                checks = {
                    "same": analysis.input_grid,
                    "rotation_90": np.rot90(
                        analysis.input_grid,
                        1
                    ),
                    "rotation_180": np.rot90(
                        analysis.input_grid,
                        2
                    ),
                    "rotation_270": np.rot90(
                        analysis.input_grid,
                        3
                    ),
                    "flipped_h": np.fliplr(
                        analysis.input_grid
                    ),
                    "flipped_v": np.flipud(
                        analysis.input_grid
                    ),
                    "flipped_h_rotation_90": np.rot90(
                        np.fliplr(analysis.input_grid),
                        1
                    ),
                    "flipped_h_rotation_270": np.rot90(
                        np.fliplr(analysis.input_grid),
                        3
                    ),
                }

                print(
                    "\nALL MATCHING GRID TRANSFORMS:",
                    file=debug_file
                )

                for name, transformed_grid in checks.items():

                    if np.array_equal(
                        transformed_grid,
                        analysis.output_grid
                    ):
                        print(
                            name,
                            file=debug_file
                        )
    
            if self.debug_enabled("endpoint_path_transformations"):
    
                transformations = (
                    self.find_bent_endpoint_path_transformations(
                        analysis.input_grid,
                        analysis.output_grid,
                        analysis.input_shapes
                    )
                )
    
                print(
                    "\nENDPOINT PATH TRANSFORMATIONS:",
                    file=debug_file
                )
    
                for transformation in transformations:
                    print(
                        transformation,
                        file=debug_file
                    )


    def debug_bar_analysis(
            self,
            analysis: ProblemAnalysis,
            debug_file
        ) -> None:
    
            if not (
                self.debug_enabled("single_bar")
                or self.debug_enabled("progressive_bar")
            ):
                return
    
            bar_info = self.get_single_bar_info(
                analysis.input_grid
            )
    
            if self.debug_enabled("single_bar"):
                print(
                    "SINGLE BAR INFO:",
                    bar_info,
                    file=debug_file
                )
    
            if not self.debug_enabled("progressive_bar"):
                return
    
            if bar_info is None:
                return
    
            sequence_count = analysis.output_grid.shape[0]
    
            predicted_grid = self.build_progressive_bar_grid(
                bar_info,
                sequence_count,
                "top",
                1
            )
    
            print(
                "PROGRESSIVE BAR GRID:",
                file=debug_file
            )
    
            print(
                predicted_grid,
                file=debug_file
            )
    
            print(
                "PROGRESSIVE BAR MATCH:",
                np.array_equal(
                    predicted_grid,
                    analysis.output_grid
                ),
                file=debug_file
            )
    
            print(
                "PROGRESSIVE BAR TRANSFORMATIONS:",
                self.find_progressive_bar_transformations(
                    analysis.input_grid,
                    analysis.output_grid
                ),
                file=debug_file
            )

    def debug_color_frequency_analysis(
            self,
            analysis: ProblemAnalysis,
            debug_file
        ) -> None:
    
            if self.debug_enabled("color_frequency_order"):
    
                print(
                    "COLOR FREQUENCY ORDER:",
                    self.get_color_frequency_order(
                        analysis.input_grid
                    ),
                    file=debug_file
                )
    
            if self.debug_enabled(
                "color_frequency_transformations"
            ):
    
                print(
                    "COLOR FREQUENCY TRANSFORMATIONS:",
                    self.find_color_frequency_transformations(
                        analysis.input_grid,
                        analysis.output_grid
                    ),
                    file=debug_file
                )
    
            if self.debug_enabled(
                "object_color_frequency_order"
            ):
    
                for exclude_source in (
                    "grid_color",
                    "highest_object_count"
                ):
    
                    object_color_order = (
                        self.get_object_color_frequency_order(
                            analysis.input_shapes,
                            exclude_source
                        )
                    )
    
                    print(
                        f"OBJECT COLOR FREQUENCY ORDER "
                        f"({exclude_source}):",
                        object_color_order,
                        file=debug_file
                    )
    
            if self.debug_enabled(
                "object_color_frequency_transformations"
            ):
    
                print(
                    "OBJECT COLOR FREQUENCY TRANSFORMATIONS:",
                    self.find_object_color_frequency_transformations(
                        analysis.input_shapes,
                        analysis.output_grid
                    ),
                    file=debug_file
                )

    def debug_container_analysis(
            self,
            analysis: ProblemAnalysis,
            debug_file
        ) -> None:
    
            container_topics = {
                "hollow_containers",
                "container_color_counts",
                "container_cell_relationships",
                "container_count_transformations"
            }
    
            if not self.debug_topics.intersection(
                container_topics
            ):
                return
    
            relationships = (
                self.get_container_cell_relationships(
                    analysis.input_grid,
                    analysis.input_shapes
                )
            )
    
            if self.debug_enabled(
                "container_color_counts"
            ):
    
                counts = (
                    self.get_container_referenced_color_counts(
                        relationships
                    )
                )
    
                print(
                    "\nCONTAINER REFERENCED COLOR COUNTS:",
                    file=debug_file
                )
    
                print(
                    "inside:",
                    counts["inside"],
                    file=debug_file
                )
    
                print(
                    "outside:",
                    counts["outside"],
                    file=debug_file
                )
    
            if self.debug_enabled(
                "container_cell_relationships"
            ):
    
                print(
                    "\nCONTAINER CELL RELATIONSHIPS:",
                    file=debug_file
                )
    
                for relationship in relationships:
                    print(
                        relationship,
                        file=debug_file
                    )
    
            if self.debug_enabled(
                "container_count_transformations"
            ):
    
                transformations = (
                    self.find_container_count_transformations(
                        analysis.input_grid,
                        analysis.input_shapes,
                        analysis.output_grid,
                        analysis.output_shapes
                    )
                )
    
                print(
                    "\nCONTAINER COUNT TRANSFORMATIONS:",
                    file=debug_file
                )
    
                for transformation in transformations:
                    print(
                        transformation,
                        file=debug_file
                    )
    
            if self.debug_enabled(
                "hollow_containers"
            ):
    
                print(
                    "\nHOLLOW CONTAINERS AND ENCLOSED SHAPES:",
                    file=debug_file
                )
    
                for container in analysis.input_shapes:
    
                    if not container.is_hollow:
                        continue
    
                    enclosed_shapes = self.get_enclosed_shapes(
                        container,
                        analysis.input_shapes
                    )
    
                    print(
                        f"container={container.object_id}, "
                        f"color={container.color}, "
                        f"enclosed="
                        f"{[shape.object_id for shape in enclosed_shapes]}",
                        file=debug_file
                    )
    
                    for shape in enclosed_shapes:
    
                        print(
                            f"  shape={shape.object_id}, "
                            f"color={shape.color}, "
                            f"cells={len(shape.cells)}",
                            file=debug_file
                        )

    def debug_shape_analysis(
            self,
            analysis: ProblemAnalysis,
            debug_file
        ) -> None:
    
            if self.debug_enabled(
                "shape_cell_coverage"
            ):
    
                shape_cells = set()
    
                for shape in analysis.input_shapes:
                    for cell in shape.cells:
                        shape_cells.add(cell)
    
                grid_cells = set()
    
                for row in range(
                    analysis.input_grid.shape[0]
                ):
                    for column in range(
                        analysis.input_grid.shape[1]
                    ):
    
                        if (
                            analysis.input_grid[
                                row,
                                column
                            ] != 0
                        ):
                            grid_cells.add(
                                (row, column)
                            )
    
                print(
                    "\nSHAPE CELL COVERAGE:",
                    file=debug_file
                )
    
                print(
                    "grid cells:",
                    len(grid_cells),
                    file=debug_file
                )
    
                print(
                    "shape cells:",
                    len(shape_cells),
                    file=debug_file
                )
    
                print(
                    "missing:",
                    sorted(
                        grid_cells - shape_cells
                    ),
                    file=debug_file
                )
    
            if self.debug_enabled("input_shapes"):
    
                print(
                    "\nINPUT SHAPES:",
                    file=debug_file
                )
    
                for shape in analysis.input_shapes:
    
                    print(
                        f"id={shape.object_id}, "
                        f"color={shape.color}, "
                        f"cells={len(shape.cells)}, "
                        f"height={shape.height}, "
                        f"width={shape.width}, "
                        f"bounds="
                        f"({shape.top},{shape.left})-"
                        f"({shape.bottom},{shape.right}), "
                        f"target_axis="
                        f"{self.get_target_axis(shape)}",
                        file=debug_file
                    )
    
                    if shape.is_hollow:
    
                        hollow_regions = (
                            self.get_hollow_regions(
                                analysis.input_grid,
                                shape
                            )
                        )
    
                        print(
                            f"  hollow_regions="
                            f"{len(hollow_regions)}",
                            file=debug_file
                        )
    
                    open_container_info = (
                        self.get_open_container_info(
                            shape
                        )
                    )
    
                    if open_container_info is not None:
    
                        print(
                            f"OPEN CONTAINER: "
                            f"{shape.object_id}, "
                            f"{open_container_info}",
                            file=debug_file
                        )
    
            if self.debug_enabled("output_shapes"):
    
                print(
                    "\nOUTPUT SHAPES:",
                    file=debug_file
                )
    
                for shape in analysis.output_shapes:
    
                    print(
                        f"id={shape.object_id}, "
                        f"color={shape.color}, "
                        f"cells={len(shape.cells)}, "
                        f"height={shape.height}, "
                        f"width={shape.width}, "
                        f"bounds="
                        f"({shape.top},{shape.left})-"
                        f"({shape.bottom},{shape.right})",
                        file=debug_file
                    )

    def debug_container_pair_analysis(
            self,
            analysis: ProblemAnalysis,
            debug_file
        ) -> None:
    
            if not self.debug_enabled(
                "container_pairs"
            ):
                return
    
            print(
                "\nCONTAINER PAIRS:",
                file=debug_file
            )
    
            for pair in self.get_container_pairs(
                analysis.input_shapes
            ):
    
                first = pair["first"]
                first_info = pair["first_info"]
    
                second = pair["second"]
                second_info = pair["second_info"]
    
                print(
                    f"OPEN CONTAINER PAIR: "
                    f"{first.object_id} "
                    f"{first_info['solid_side']} + "
                    f"{second.object_id} "
                    f"{second_info['solid_side']}",
                    file=debug_file
                )
    
                contained_shapes = (
                    self.get_paired_container_shapes(
                        first,
                        second,
                        analysis.input_shapes
                    )
                )
    
                print(
                    "PAIR CONTAINED:",
                    [
                        shape.object_id
                        for shape in contained_shapes
                    ],
                    file=debug_file
                )

    def debug_mapping_analysis(
            self,
            analysis: ProblemAnalysis,
            debug_file
        ) -> None:
    
            if self.debug_enabled("color_mappings"):
    
                print(
                    "\nCOLOR MAPPINGS:",
                    file=debug_file
                )
    
                for mapping in analysis.color_mappings:
                    print(
                        mapping,
                        file=debug_file
                    )
    
            if self.debug_enabled(
                "color_key_mappings"
            ):
    
                print(
                    "\nCOLOR KEY MAPPINGS:",
                    self.find_color_key_mappings(
                        analysis.input_grid,
                        analysis.input_shapes
                    ),
                    file=debug_file
                )

    def debug_region_analysis(
            self,
            analysis: ProblemAnalysis,
            debug_file
        ) -> None:
    
            if self.debug_enabled(
                "region_quad_completions"
            ):
    
                print(
                    "\nREGION QUAD COMPLETIONS:",
                    self.find_sig_region_groups(
                        analysis.input_grid,
                        analysis.input_regions
                    ),
                    file=debug_file
                )
    
            if self.debug_enabled(
                "input_regions"
            ):
    
                print(
                    "INPUT REGIONS:",
                    len(analysis.input_regions),
                    file=debug_file
                )

    def debug_enclosed_shape_analysis(
            self,
            analysis: ProblemAnalysis,
            change_candidates: list[dict],
            debug_file
        ) -> None:
    
            if self.debug_enabled(
                "enclosed_shape_transformations"
            ):
    
                print(
                    "\nENCLOSED SHAPE TRANSFORMATIONS:",
                    file=debug_file
                )
    
                for transformation in (
                    analysis.input_output_transformations
                ):
    
                    if (
                        transformation.get(
                            "transformation"
                        )
                        == "transform_enclosed_shapes"
                    ):
    
                        print(
                            transformation,
                            file=debug_file
                        )
    
            if self.debug_enabled(
                "enclosed_shape_candidates"
            ):
    
                print(
                    "\nENCLOSED SHAPE CHANGE CANDIDATES:",
                    file=debug_file
                )
    
                for candidate in change_candidates:
    
                    if (
                        candidate.get("change_type")
                        == "transform_enclosed_shapes"
                    ):
    
                        print(
                            candidate,
                            file=debug_file
                        )

    def debug_slot_analysis(
            self,
            analysis: ProblemAnalysis,
            change_candidates: list[dict],
            debug_file
        ) -> None:
    
            if self.debug_enabled("object_slots"):
    
                print(
                    "\nOBJECT SLOTS:",
                    file=debug_file
                )
    
                for shape in analysis.input_shapes:
    
                    slots = self.find_object_slots(
                        analysis.input_grid,
                        shape
                    )
    
                    if slots:
    
                        print(
                            f"target={shape.object_id}, "
                            f"color={shape.color}, "
                            f"slots={slots}",
                            file=debug_file
                        )
    
            if self.debug_enabled("slot_matches"):
    
                print(
                    "\nSLOT MATCHES:",
                    file=debug_file
                )
    
                for target_shape in (
                    analysis.input_shapes
                ):
    
                    slots = self.find_object_slots(
                        analysis.input_grid,
                        target_shape
                    )
    
                    if not slots:
                        continue
    
                    matches = (
                        self.get_shape_slot_matches(
                            analysis.input_shapes,
                            target_shape,
                            slots
                        )
                    )
    
                    for match in matches:
    
                        print(
                            f"source="
                            f"{match['source_shape'].object_id}, "
                            f"slot={match['slot']}, "
                            f"rotation="
                            f"{match['rotation']}",
                            file=debug_file
                        )
    
            if self.debug_enabled(
                "slot_move_match"
            ):
    
                slot_output = (
                    self.apply_move_to_object_slot(
                        analysis.input_grid,
                        analysis.input_shapes
                    )
                )
    
                print(
                    "\nSLOT MOVE MATCH:",
                    np.array_equal(
                        slot_output,
                        analysis.output_grid
                    ),
                    file=debug_file
                )
    
            if self.debug_enabled(
                "slot_move_transformations"
            ):
    
                print(
                    "\nSLOT MOVE TRANSFORMATIONS:",
                    self.find_slot_move_transformations(
                        analysis.input_grid,
                        analysis.output_grid,
                        analysis.input_shapes
                    ),
                    file=debug_file
                )
    
            if self.debug_enabled(
                "fit_slot_candidates"
            ):
    
                print(
                    "\nFIT SLOT CANDIDATES:",
                    file=debug_file
                )
    
                for candidate in change_candidates:
    
                    if (
                        candidate.get("change_type")
                        == "move_to_object"
                        and candidate.get("move_type")
                        == "fit_slot"
                    ):
    
                        print(
                            candidate,
                            file=debug_file
                        )

    def debug_validated_changes(
                self,
                validated_changes: list[dict]
            ) -> None:
    
                with open(self.output_file, "a") as debug_file:
    
                    self.debug_print("validated_changes", "\n==============================", file=debug_file)
                    self.debug_print("validated_changes", "VALIDATED CHANGES", file=debug_file)
                    self.debug_print("validated_changes", "==============================", file=debug_file)
    
                    if not validated_changes:
                        self.debug_print("validated_changes", "None", file=debug_file)
                        return
    
                    for change in validated_changes:
                        self.debug_print("validated_changes", change, file=debug_file)

    def print_frame(self, frame: dict, label: str = "", file=None):
            if file is None:
                with open(self.output_file, "a") as debug_file:
                    self.print_frame(frame, label, file=debug_file)
                return
    
            if label:
                print(label, file=file)
    
            for key, value in frame.items():
                print(f"{key} = {value}", file=file)
