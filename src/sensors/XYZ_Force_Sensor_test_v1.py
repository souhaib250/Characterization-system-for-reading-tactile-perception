#!/usr/bin/env python
from __future__ import print_function
import csv
# -*- coding: utf-8 -*-

import serial
import time
import matplotlib.pyplot as plt
from datetime import datetime
import logging
import threading
import sys
from postep256usb import PoStep256USB
from simple_pid import PID

import argparse #1337
import os 


#plt.ion()
ser = serial.Serial('/dev/ttyUSB0',115200, timeout=5)
time.sleep(0.1)# open serial port - XYZ_Force_Sensor.

# create an empty list to store the responses
responsesX = []
responsesY = []
responsesZ = []
timeList = []
#ser.write(b'T')
#ser.write(b'T')
# create a figure and a plot
fig, (axX,axY,axZ) = plt.subplots(3,1)
lineX, = axX.plot([], [])
lineY, = axY.plot([], [])
lineZ, = axZ.plot([], [])
#ser.write(b'T')
suffix = "XYZ_Shear_PDMS_BC_Y"
now = datetime.now()
dateAndTime = now.strftime("%Y-%m-%d_%H-%M-%S_")
timeBegin = time.time()  # Initial target ForceZ value



# function to update the plot
def update_plot(responsesX,responsesY,responsesZ,timeList):

    # update the data of the plot
    lineX.set_data(range(len(responsesX)), responsesX)
    lineY.set_data(range(len(responsesY)), responsesY)
    lineZ.set_data(range(len(responsesZ)), responsesZ)
    # set the limits of the plot
    axX.set_xlim(0, len(timeList))
    axY.set_xlim(0, len(timeList))
    axZ.set_xlim(0, len(timeList))
    axX.set_ylim(min(responsesX), max(responsesX))
    axY.set_ylim(min(responsesY), max(responsesY))
    axZ.set_ylim(min(responsesZ), max(responsesZ))
    #axX.set_title("X Responses")
    axX.set_xlabel("Time [s]")
    axX.set_ylabel("Force_X [N]")
    #axY.set_title("Y Responses")
    axY.set_xlabel("Time [s]")
    axY.set_ylabel("Force_Y [N]")
    #axZ.set_title("Z Responses")
    axZ.set_xlabel("Time[s]")
    axZ.set_ylabel("Force_Z [N]")
    # redraw the plot
    fig.canvas.draw()
    fig.canvas.flush_events()
# open the file in write mode

# send the command to the Arduino board in a loop

def wait_for_position():

    while True:
        data = postep.read_stream()
        #print("Received: {}".format(data))
        if data["pos"] == data["final"]:
            print("Reached: {}".format(data["final"]))
            break
        time.sleep(0.1)

def listener(target_ForceZ, Time_Inter, Max_Force, step):
    script_dir = os.path.dirname(os.path.abspath(__file__))
    measures_dir = os.path.join(script_dir, 'measures_Z')
    os.makedirs(measures_dir, exist_ok=True)
    file_path = os.path.join(measures_dir, dateAndTime + suffix + ".txt")
    
    # NEW: Variables for timing the brief touch
    contact_start_time = None
    contact_duration = 1.0  # Duration in seconds to stay in contact

    with open(file_path, "w") as file:
        file.write("Time(s),Force_X,Force_Y(N),Force_Z\n")
        period = 0.5
        measurementNumber = 0.0
        
        while True:
            try:
                timeList.append(time.time()-timeBegin)
                
                # Reading sensor values
                ser.write(b'X')
                responseX = ser.readline().strip().decode() or "0.00"
                ser.write(b'Y')
                responseY = ser.readline().strip().decode() or "0.00"
                ser.write(b'Z')
                responseZ = ser.readline().strip().decode() or "0.00"

                fX, fY, fZ = float(responseX), float(responseY), float(responseZ)

                # NEW: Brief Touch Timing Logic
                # If current Z force reaches target (e.g., -3N), start the timer [cite: 160]
                if abs(fZ) >= abs(target_ForceZ):
                    if contact_start_time is None:
                        contact_start_time = time.time()
                        print(f"Target force {target_ForceZ}N reached. Timing...")

                    # Check if the brief contact duration has elapsed
                    if time.time() - contact_start_time > contact_duration:
                        print(f"Brief touch finished ({contact_duration}s). Stopping.")
                        postep.run_sleep(False)  # Stop the motor [cite: 339, 340]
                        ser.close()
                        sys.exit(0)

                # PID motor control
                motorSpeed = float(pid(fZ))
                if (motorSpeed > 0):
                    postep.move_speed(abs(motorSpeed), "acw")  # Moving down
                else:
                    postep.move_speed(abs(motorSpeed), "cw")   # Moving up

                # Data Logging
                if(time.time()-timeBegin > measurementNumber*period):
                    measurementNumber += 1
                    file.write(f"{timeList[-1]},{fX},{fY},{fZ}\n")

            except KeyboardInterrupt:
                postep.run_sleep(False)
                ser.close()
                exit()
#===============================================================================
# MAIN METHOD
#===============================================================================
if __name__ == '__main__':
	# Parse command-line arguments #1337
    parser = argparse.ArgumentParser(description='Run XYZ force sensor test.') #1337
    parser.add_argument('--forcez', type=float, help='Target Z-axis force', required=True) #1337
    args = parser.parse_args() #1337

# Use the provided target force Z
    target_ForceZ = args.forcez #1337
# Print or log the received target force Z value #1337
    print("Received target force Z:", target_ForceZ) #1337




    print("[Initialising XYZ_visualiser...]\n")
    #rospy.init_node('XYZ_visualiser', anonymous=True,)
    postep = PoStep256USB(logging.INFO)
    # defined to show only errors as log values, set to logging.INFO or logging.DEBUG for more

    # Check if driver was detected and configuration could be established
    if postep.device is None:
        print("Driver not found, exiting.")
        sys.exit(0)

    if postep.device is None:
        print("Driver not found, exiting.")
        sys.exit(0)
    
    # enable streaming of real-time data
    postep.enable_rt_stream()
    # set the motor to run or sleep
    #time.sleep(5)
    postep.run_sleep(True)
    #target_ForceZ =-0.5 #1337
    Max_Force = -3
    step = -0.5
    pid = PID(15, 10, 0.1, setpoint=target_ForceZ)
    pid.output_limits = (-20, 20)
    Time_Inter = 10
    listener(target_ForceZ,Time_Inter,Max_Force,step)
