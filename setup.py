from setuptools import setup, find_packages

setup(
    name='pygitup',
    version='2.5.0',
    packages=find_packages(),
    include_package_data=True,
    install_requires=[
        'requests>=2.31.0,<3',
        'PyYAML>=6.0.1,<7',
        'tqdm>=4.66.0,<5',
        'pip-audit>=2.7.0,<3',
        'questionary>=2.0.0,<3', # Replaced inquirer with questionary
        'rich>=13.0.0,<14',
        'textual>=0.50.0,<1',
        'beautifulsoup4>=4.12.0,<5',
        'cryptography>=41.0.0,<51',
    ],
    extras_require={
        'mcp': ['mcp>=1.0.0'],
    },
    entry_points={
        'console_scripts': [
            'pygitup=pygitup.main:main',
        ],
    },
    author='Frederick Abraham',
    author_email='frederickabraham547@gmail.com',
    description='A CLI tool to simplify and automate GitHub workflows.',
    long_description=open('README.md').read(),
    long_description_content_type='text/markdown',
    url='https://github.com/frederickabrah/PyGitUp',
    classifiers=[
        'Programming Language :: Python :: 3',
        'License :: OSI Approved :: MIT License',
        'Operating System :: OS Independent',
    ],
    python_requires='>=3.9',
)
