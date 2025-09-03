from setuptools import setup, find_packages

setup(
    name="xwj_pypackage",
    version="0.1.0",
    author="xu weijin",
    author_email="783289637@qq.com",
    description="工具包和task",
    packages=find_packages(where="src"),  # 明确指定在src目录中查找包
    package_dir={"": "src"},              # 将根包映射到src目录
    python_requires=">=3.11",
)