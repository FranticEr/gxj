import os
from glob import glob

class File_Glob:
    def __init__(self, root_folder: str, file_name: str = 'add_**.csv', level: int = 1, recursive: bool = False) -> None:
        """
        Initialize a file glob pattern searcher.
        
        Parameters:
        -----------
        root_folder : str
            The root directory path where the search will start.
        file_name : str, optional
            Filename pattern with wildcards (e.g., '*.csv'). Default is 'add_**.csv'.
            Supports standard glob wildcards: 
            - * matches any character sequence
            - ** matches nested directories (requires recursive=True)
            - ? matches any single character
            - [seq] matches any character in sequence
        level : int, optional
            Search depth in directory hierarchy. Default is 1 (immediate subdirectories).
            - 0: Root directory only
            - n: Search in n-level nested directories
            Ignored if `recursive=True`.
        recursive : bool, optional
            Enable recursive directory traversal. Default is False.
            If True, searches all subdirectories regardless of `level`.
        """
        self.root_folder = root_folder  # Corrected attribute name (was root_foler)
        self.level = level
        self.recursive = recursive
        self.file_name = file_name

    def get_file_path_list(self) -> list[str]:
        """
        Search for files matching the initialized pattern.
        
        Returns:
        --------
        list[str]
            Sorted list of absolute paths to matching files.
            
        Raises:
        -------
        ValueError
            If `level` is negative.
            
        Implementation Details:
        -----------------------
        - Uses `glob` with platform-independent path construction
        - For non-recursive search:
            Builds path pattern: root_folder/*/.../*/file_name (n=level times)
        - For recursive search:
            Uses ** wildcard and sets glob(recursive=True)
            (level parameter is ignored)
        - Automatically sorts results lexicographically
        """
        # Validate level
        if self.level < 0:
            raise ValueError("Level must be >= 0")
        
        # Build search pattern based on parameters
        if self.recursive:
            search_path = os.path.join(self.root_folder, '**', self.file_name)
        else:
            # Create * placeholder for each directory level
            dir_levels = ['*'] * self.level
            search_path = os.path.join(self.root_folder, *dir_levels, self.file_name)
            
        # Perform glob search and sort results
        matched_files = glob(search_path, recursive=self.recursive)
        return sorted(matched_files)