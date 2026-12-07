import javax.swing.*;
import javax.swing.event.ChangeEvent;
import javax.swing.event.ChangeListener;
import java.awt.*;

public class ColorChooser_example extends JPanel {

    private static final long serialVersionUID = 1L;

    private JSlider rSlider, gSlider, bSlider;
    private JTextField rField, gField, bField;

    public ColorChooser_example() {

        setLayout(new GridLayout(2, 3, 10, 10));

        rSlider = new JSlider(0, 255, 0);
        gSlider = new JSlider(0, 255, 0);
        bSlider = new JSlider(0, 255, 0);
        
        rField = new JTextField("0");
        gField = new JTextField("0");
        bField = new JTextField("0");
        rField.setEditable(false);
        gField.setEditable(false);
        bField.setEditable(false);

        // Add components to panel
        add(rSlider);
        add(gSlider);
        add(bSlider);

        add(rField);
        add(gField);
        add(bField);

        // Add listeners so text fields update when sliders move
        rSlider.addChangeListener(new SliderListener());
        gSlider.addChangeListener(new SliderListener());
        bSlider.addChangeListener(new SliderListener());
    }

    // Listener that updates text fields when sliders change
    private class SliderListener implements ChangeListener {
        @Override
        public void stateChanged(ChangeEvent e) {
            rField.setText(String.valueOf(rSlider.getValue()));
            gField.setText(String.valueOf(gSlider.getValue()));
            bField.setText(String.valueOf(bSlider.getValue()));
        }
    }

    public Color getSelectedColor() {
        return new Color(
            rSlider.getValue(),
            gSlider.getValue(),
            bSlider.getValue()
        );
    }

    public static void main(String[] args) {
    SwingUtilities.invokeLater(() -> {
        JFrame frame = new JFrame("Color Chooser Example");
        frame.setDefaultCloseOperation(JFrame.EXIT_ON_CLOSE);
        frame.setSize(600, 400);
        frame.setLayout(new BorderLayout(10, 10));

        ColorChooser_example chooser = new ColorChooser_example();
        RectanglePanel rectangle = new RectanglePanel();
        rectangle.setColor(chooser.getSelectedColor());

        // Listen to slider changes
        ChangeListener listener = e -> {
            rectangle.setColor(chooser.getSelectedColor());
        };

        chooser.rSlider.addChangeListener(listener);
        chooser.gSlider.addChangeListener(listener);
        chooser.bSlider.addChangeListener(listener);

        frame.add(chooser, BorderLayout.NORTH);
        frame.add(rectangle, BorderLayout.CENTER);

        frame.setVisible(true);
    });
    }
}

