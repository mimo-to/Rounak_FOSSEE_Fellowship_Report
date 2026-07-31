import math

# Material and geometric properties
def calc_bolt_shear_capacity(bolt_diameter, ultimate_tensile_strength, gamma_mb):
    """
    Calculate the shear capacity of a single bolt.
    
    Parameters:
        bolt_diameter (float): Diameter of the bolt (in mm).
        ultimate_tensile_strength (float): Ultimate tensile strength of the bolt material (in MPa).
        gamma_mb (float): Partial safety factor for bolts.

    Returns:
        float: Shear capacity of the bolt in kN.
    """
    nominal_shear_strength = 0.6 * math.pi * (bolt_diameter / 2)**2 * ultimate_tensile_strength
    shear_capacity = nominal_shear_strength / gamma_mb
    return shear_capacity / 1000  # Convert to kN


def calc_bearing_capacity(bolt_diameter, plate_thickness, fu_plate, e, p, gamma_mb):
    """
    Calculate the bearing capacity of a single bolt.
    
    Parameters:
        bolt_diameter (float): Diameter of the bolt (in mm).
        plate_thickness (float): Thickness of the connected plate (in mm).
        fu_plate (float): Ultimate tensile strength of the plate material (in MPa).
        e (float): Edge distance (in mm).
        p (float): Pitch distance (in mm).
        gamma_mb (float): Partial safety factor for bolts.

    Returns:
        float: Bearing capacity of the bolt in kN.
    """
    kb = min(e / (3 * bolt_diameter), p / (3 * bolt_diameter) - 0.25, fu_plate / 250, 1)
    bearing_strength = 2.5 * kb * bolt_diameter * plate_thickness * fu_plate
    bearing_capacity = bearing_strength / gamma_mb
    return bearing_capacity / 1000  # Convert to kN


def calc_connection_capacity(number_of_bolts, bolt_shear_capacity, bolt_bearing_capacity):
    """
    Calculate the total capacity of the bolted connection.

    Parameters:
        number_of_bolts (int): Number of bolts in the connection.
        bolt_shear_capacity (float): Shear capacity of a single bolt (in kN).
        bolt_bearing_capacity (float): Bearing capacity of a single bolt (in kN).

    Returns:
        float: Total connection capacity in kN.
    """
    return number_of_bolts * min(bolt_shear_capacity, bolt_bearing_capacity)


def check_connection(load_applied, connection_capacity):
    """
    Verify if the connection is adequate for the applied load.

    Parameters:
        load_applied (float): Applied load on the connection (in kN).
        connection_capacity (float): Total capacity of the connection (in kN).

    Returns:
        str: Result of the check.
    """
    if connection_capacity >= load_applied:
        return "Connection is safe."
    else:
        return "Connection is unsafe."


# Input parameters
bolt_diameter = 16  # in mm
ultimate_tensile_strength_bolt = 400  # in MPa
gamma_mb_bolt = 1.25  # Partial safety factor for bolts

plate_thickness = 10  # in mm
ultimate_tensile_strength_plate = 410  # in MPa
edge_distance = 30  # in mm
pitch_distance = 50  # in mm

number_of_bolts = 4
applied_load = 120  # in kN

# Perform calculations
bolt_shear = calc_bolt_shear_capacity(bolt_diameter, ultimate_tensile_strength_bolt, gamma_mb_bolt)
bolt_bearing = calc_bearing_capacity(
    bolt_diameter, plate_thickness, ultimate_tensile_strength_plate, 
    edge_distance, pitch_distance, gamma_mb_bolt
)
connection_capacity = calc_connection_capacity(number_of_bolts, bolt_shear, bolt_bearing)

# Output results
print(f"Shear capacity of a single bolt: {bolt_shear:.2f} kN")
print(f"Bearing capacity of a single bolt: {bolt_bearing:.2f} kN")
print(f"Total connection capacity: {connection_capacity:.2f} kN")
print(f"Applied load: {applied_load:.2f} kN")
print(check_connection(applied_load, connection_capacity))
