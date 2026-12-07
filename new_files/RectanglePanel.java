import javax.swing.*;
import java.awt.*;
import java.util.Objects;

public class RectanglePanel extends JPanel {

    private static final long serialVersionUID = 1L;
    private Color color = Color.BLACK;

    public void setColor(Color color) {
        this.color = Objects.requireNonNull(color, "color");
        repaint();
    }

    @Override
    protected void paintComponent(Graphics graphics) {
        super.paintComponent(graphics);
        graphics.setColor(color);
        graphics.fillRect(0, 0, getWidth(), getHeight());
    }
}
