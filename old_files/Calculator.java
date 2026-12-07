import javax.swing.*;
import java.awt.*;
import java.awt.event.ActionListener;
public class Calculator {
    
    public static void main(String[] args) {
        JFrame frame = new JFrame("Swing Calculator");
        frame.setDefaultCloseOperation(JFrame.EXIT_ON_CLOSE);
        frame.setSize(800, 600);

        JTextField display = new JTextField();
        display.setEditable(false);
        display.setFont(new Font("Arial", Font.BOLD, 30));
        display.setHorizontalAlignment(JTextField.RIGHT);
        frame.add(display, BorderLayout.NORTH);

        JPanel buttonPanel = new JPanel();
        buttonPanel.setLayout(new GridLayout(5, 7, 5, 5));
        String[] buttons = {
            "Rad", "Deg", "x!", "(", ")", "%", "AC", "Inv", "sin", "ln", "7", "8", "9", "/", "Pi", "cos", "log", "4", "5", "6", "x", "E", "tan", "root", "1", "2", "3", "-", "Ans", "EXP", "Pow", "0", ".", "=", "+"
        };

        ActionListener notImplementedListener = e -> {
        JOptionPane.showMessageDialog(
            frame,
            "Calculator is not functional yet.",
            "Error",
            JOptionPane.ERROR_MESSAGE
    );
};

        for (String text : buttons) {
            JButton button = new JButton(text);
            button.setFont(new Font("Arial", Font.PLAIN, 24));
            button.addActionListener(notImplementedListener);
            buttonPanel.add(button);
        }

        frame.add(buttonPanel, BorderLayout.CENTER);
        frame.setVisible(true);
    }
}