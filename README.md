# Turtle Controller ROS2

Este paquete fue desarrollado como parte de la práctica del primer corte de la materia de ROS2. 
La idea es controlar una tortuga del paquete turtlesim usando diferentes modos de operación, 
implementados con servicios y acciones de ROS2.

## ¿Qué hace?

El nodo principal permite cambiar entre tres modos:

- **Manual**: la tortuga no recibe comandos del nodo, se puede mover con rqt o teleop normalmente.
- **Círculos**: la tortuga empieza a girar en círculo desde donde esté. Se puede elegir si gira 
  a la derecha (cw) o a la izquierda (ccw).
- **Trayectoria**: la tortuga recorre 3 puntos en orden. Si quieres detenerla antes de que termine 
  puedes cancelar la acción y vuelve al modo manual sola cuando termina.

## Lo que necesitas tener instalado

- ROS2 Jazzy
- turtlesim

## Cómo correrlo

Primero clona el repositorio y compila:
```bash
cd ~/ros2_ws/src
git clone https://github.com/Dominguito1/turtle_controller_ros2.git
cd ~/ros2_ws
colcon build
source install/setup.bash
```

Luego abre tres terminales:

**Terminal 1:**
```bash
ros2 run turtlesim turtlesim_node
```

**Terminal 2:**
```bash
ros2 run turtle_controller controller
```

**Terminal 3 - ejemplos de uso:**
```bash
# Cambiar a modo manual
ros2 service call /set_mode turtle_interfaces/srv/SetMode "{mode: 'manual', direction: ''}"

# Círculos a la izquierda
ros2 service call /set_mode turtle_interfaces/srv/SetMode "{mode: 'circles', direction: 'ccw'}"

# Círculos a la derecha
ros2 service call /set_mode turtle_interfaces/srv/SetMode "{mode: 'circles', direction: 'cw'}"

# Iniciar trayectoria
ros2 service call /set_mode turtle_interfaces/srv/SetMode "{mode: 'trajectory', direction: ''}"
ros2 action send_goal /follow_trajectory turtle_interfaces/action/FollowTrajectory "{start: true}" --feedback
```

## Estructura del proyecto

- `turtle_interfaces/` — definición del servicio SetMode y la acción FollowTrajectory
- `turtle_controller/` — nodo principal con la lógica de control
