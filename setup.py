from setuptools import setup, find_packages

setup(
    name='CwnGraph',
    version='0.6.0',
    packages=find_packages(),
    # PEP 561: the package ships inline type annotations
    package_data={"CwnGraph": ["py.typed"]},
    license='GPL GNUv3',
    author="NTUGIL LOPE Lab",   
    setup_requires=["wheel"],
    install_requires=["gdown>=4.4.0", "requests", "nltk"],
    description="A CWN Python binding with graph structure",
    long_description="A CWN Python binding with graph structure",
    long_description_content_type="text/plain",
    classifiers=[
        "Typing :: Typed",
    ],
)
