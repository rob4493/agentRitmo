import pytest
from app.meaningValidator import validateMeaning
from app.composePreservation import reviewAdaptationFidelity


def categories(source,output):
    base=validateMeaning(source,output).findings
    return {finding.category for finding in base+reviewAdaptationFidelity(source,output,base)}


def testEquivalentFortyShouldNotProduceNumericWarning():
    assert not {'numericalChange','quantityChanged'} & categories('40 people started the pilot.','Forty people started the pilot.')


@pytest.mark.parametrize('source,output',[
    ('40 people started.','4 people started.'),
    ('40 people started.','People started.'),
    ('Version 4.0 is preliminary.','Version 4 is preliminary.'),
    ('The cost is $40.','The cost is $4.'),
    ('The deadline is December 4.','The deadline is December 5.'),
])
def testMaterialNumbersRemainFlagged(source,output):
    assert 'numericalChange' in categories(source,output)


def testWordQuantitiesStillFlagChanges():
    assert 'quantityChanged' in categories('Two issues remain.','Three issues remain.')
